"""Genera el informe de revisión de un fichero de código (práctica 12, R1 · DevAssist).

Reparto del trabajo (apartado 12.4):
- Código (``analisis.py`` y este módulo): plantilla, tablas, cifras, líneas, secciones de la guía, pruebas y su
  resultado, orden de commits y fuentes.
- LLM: solo cuatro párrafos de redacción (resumen, explicación de los incumplimientos, de las pruebas y de la
  refactorización) a partir de los datos que se le pasan.

Uso, desde la raíz del curso:
    python -m equipos.e1_devassist.documental.generar tarifas/calculo.py
    python -m equipos.e1_devassist.documental.generar --todas
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from string import Template
from typing import Any

from pydantic import BaseModel, Field

from comun import llm

from .analisis import (
    DIR_EQUIPO,
    DIR_DOCUMENTAL,
    F_ESTILO,
    F_FICHERO,
    F_GUIA,
    F_NOMBRES,
    F_PRUEBAS,
    DatosRevision,
    analizar,
    huella,
)

PLANTILLA = DIR_DOCUMENTAL / "plantilla_informe_revision.md"
SALIDAS = DIR_EQUIPO / "salidas"

# Las cinco entradas de la práctica: dos ficheros heredados del repositorio y tres del equipo (limpio, intermedio
# y con muchos incumplimientos) para cubrir casos distintos.
ENTRADAS = [
    "tarifas/calculo.py",
    "tarifas/descuentos.py",
    "documental/entradas/precio_iva.py",
    "documental/entradas/rutas.py",
    "documental/entradas/informe_envios.py",
]

SECCIONES_INFORME = ["1. Resumen", "2. Cumplimiento por sección de la guía", "3. Incumplimientos detectados",
                     "4. Pruebas propuestas y resultado", "5. Propuesta de refactorización", "6. Fuentes"]
BLOQUES_REDACCION = ["resumen", "incumplimientos", "pruebas", "refactorizacion"]


class Redaccion(BaseModel):
    """Lo único que escribe el modelo."""

    resumen: str = Field(description="Dos o tres frases para la persona que revisa la merge request")
    explicacion_incumplimientos: str = Field(description="Por qué importan los incumplimientos, agrupados por regla")
    explicacion_pruebas: str = Field(description="Qué fijan las pruebas de caracterización y qué dice su resultado")
    explicacion_refactorizacion: str = Field(description="Cómo aplicar los cambios propuestos en orden y sin romper nada")


SISTEMA_REDACCION = """Eres DevAssist, el asistente de revisión de código de Atlántica Logística.
Redactas en español los párrafos de un informe de revisión. La estructura, las tablas y las cifras ya las ha puesto el código: tú solo explicas.

Reglas:
1. Usa SOLO los datos del JSON. No inventes líneas, reglas, funciones, cifras ni resultados.
2. No calcules nada. Si citas un número (línea, total, valor esperado), cópialo tal cual del JSON.
3. Cita las líneas como «línea N» y las secciones de la guía como «§N».
4. Si no hay incumplimientos, dilo y no propongas cambios.
5. Las pruebas son de caracterización: fijan el comportamiento ACTUAL del código (aunque sea incorrecto) para poder refactorizar sin cambiarlo. Di si pasan o fallan según "resultado_pruebas".
6. La refactorización se aplica en el orden de "cambios" y siempre después de tener las pruebas en verde.
7. Texto plano o con `código` en línea; sin títulos, sin tablas, sin bloques de código. Cada campo, como mucho 120 palabras."""

INSTRUCCION_USUARIO = "Datos de la revisión (JSON):\n$datos\n\nRedacta los cuatro campos."


# Ollama recorta SIN AVISAR la entrada que no cabe en su ventana (4096 tokens por defecto en el servidor, aunque el
# modelo admita más) y se queda con el final. Medido: unos 2,8 caracteres por token en estos textos; si el modelo
# procesa menos de 1 token por cada 4 caracteres, la entrada se ha recortado.
CARACTERES_POR_TOKEN_MAX = 4


class EntradaRecortada(RuntimeError):
    """El modelo no ha leído la entrada entera."""


def comprobar_ventana(caracteres: int) -> None:
    """Lanza ``EntradaRecortada`` si la última llamada procesó menos tokens de los que ocupa la entrada."""
    if llm.es_falso():
        return
    procesados = llm.ultima_llamada.tokens_entrada
    if procesados and procesados * CARACTERES_POR_TOKEN_MAX < caracteres:
        raise EntradaRecortada(f"El modelo procesó {procesados} tokens de una entrada de {caracteres} caracteres: "
                               "no cabe en la ventana de contexto del servidor")


def huella_prompt() -> str:
    """Huella del prompt de redacción: sistema + instrucción + esquema. Cambia si cambia cualquiera de los tres."""
    esquema = json.dumps(Redaccion.model_json_schema(), sort_keys=True, ensure_ascii=False)
    return huella(SISTEMA_REDACCION + INSTRUCCION_USUARIO + esquema)


def datos_para_llm(datos: DatosRevision) -> dict[str, Any]:
    """Vista reducida de los datos para el modelo (y para el juez): todo lo que puede decir está aquí."""
    secciones = datos.secciones_guia
    return {
        "fichero": datos.ruta,
        "lineas_codigo": datos.lineas_codigo,
        "funciones": datos.funciones,
        "total_incumplimientos": len(datos.incumplimientos),
        "incumplimientos": [{"linea": i.linea, "regla": i.regla, "seccion": f"§{i.seccion} {secciones.get(i.seccion, '')}",
                             "detalle": i.detalle} for i in datos.incumplimientos],
        "incumplimientos_por_seccion": {f"§{n} {secciones[n]}": c for n, c in datos.por_seccion.items() if c},
        "pruebas": [{"descripcion": c.descripcion, "llamada": c.llamada,
                     **({"lanza": c.lanza} if c.lanza else {"devuelve_hoy": c.esperado})} for c in datos.pruebas],
        "resultado_pruebas": {"exito": datos.resultado_pruebas["exito"], "resumen": datos.resultado_pruebas["resumen"]},
        "cambios": [{"orden": n, "regla": c["regla"], "seccion": f"§{c['seccion']}", "accion": c["accion"],
                     "lineas": c["lineas"]} for n, c in enumerate(datos.cambios, 1)],
    }


def _limpiar(texto: str) -> str:
    """Normalización por código del texto del modelo: sin títulos, sin bloques de código, sin líneas vacías dobles."""
    texto = re.sub(r"```.*?```", "", texto, flags=re.S)
    lineas = [l.rstrip() for l in texto.strip().splitlines() if not l.lstrip().startswith("#")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lineas)).strip() or "(sin redacción)"


def redactar(datos: DatosRevision, modelo: str | None = None) -> Redaccion:
    """Una llamada estructurada al modelo (temperatura 0). Si falla, el informe se genera igualmente con un aviso
    en lugar de la redacción, para que la revisión humana lo detecte."""
    entrada = Template(INSTRUCCION_USUARIO).substitute(datos=json.dumps(datos_para_llm(datos), ensure_ascii=False, indent=1))
    try:
        redaccion = llm.estructurado(entrada, Redaccion, sistema=SISTEMA_REDACCION, temperatura=0, modelo=modelo)
        comprobar_ventana(len(entrada) + len(SISTEMA_REDACCION))
    except Exception as error:  # noqa: BLE001 - punto de entrada del pipeline: se registra en el documento
        aviso = f"[Redacción no disponible: {type(error).__name__}. Revisar manualmente.]"
        return Redaccion(resumen=aviso, explicacion_incumplimientos=aviso, explicacion_pruebas=aviso,
                         explicacion_refactorizacion=aviso)
    return Redaccion(**{k: _limpiar(v) for k, v in redaccion.model_dump().items()})


# ---------------------------------------------------------------- tablas (código)
def _celda(texto: str, maximo: int = 70) -> str:
    texto = texto.replace("|", "\\|").replace("`", "'")
    return texto if len(texto) <= maximo else texto[: maximo - 1] + "…"


def tabla_secciones(datos: DatosRevision) -> str:
    filas = []
    for numero, titulo in datos.secciones_guia.items():
        cuenta = datos.por_seccion.get(numero, 0)
        if numero == 6:
            estado = f"No lo comprueba `comprobar_estilo`: se proponen {len(datos.pruebas)} pruebas (sección 4)"
            fuente = f"[{F_PRUEBAS}] [{F_GUIA}] §6"
        elif numero == 7:
            estado = "No aplica a un fichero: se revisa en la merge request"
            fuente = f"[{F_GUIA}] §7"
        else:
            estado = "❌ Incumple" if cuenta else "✅ Sin incumplimientos detectados"
            fuente = f"[{F_NOMBRES if numero == 2 else F_ESTILO}] [{F_GUIA}] §{numero}"
        filas.append(f"| §{numero} {titulo} | {cuenta} | {estado} | {fuente} |")
    return "\n".join(filas)


def tabla_incumplimientos(datos: DatosRevision) -> str:
    if not datos.incumplimientos:
        return f"No se han detectado incumplimientos [{F_ESTILO}] [{F_NOMBRES}]."
    filas = ["| # | Línea | Regla | Sección | Detalle | Evidencia en el código | Fuente |",
             "| --- | --- | --- | --- | --- | --- | --- |"]
    for n, i in enumerate(datos.incumplimientos, 1):
        herramienta = F_ESTILO if i.herramienta == "comprobar_estilo" else F_NOMBRES
        filas.append(f"| {n} | {i.linea} | `{i.regla}` | §{i.seccion} | {_celda(i.detalle)} | `{_celda(i.evidencia, 60)}` "
                     f"| [{F_FICHERO}] L{i.linea} · [{herramienta}] · [{F_GUIA}] §{i.seccion} |")
    return "\n".join(filas)


def tabla_pruebas(datos: DatosRevision) -> str:
    filas = ["| # | Prueba | Llamada | Resultado esperado (comportamiento actual) | Fuente del esperado |",
             "| --- | --- | --- | --- | --- |"]
    for n, c in enumerate(datos.pruebas, 1):
        esperado = f"lanza `{c.lanza}`" if c.lanza else f"`{_celda(c.esperado or '', 60)}`"
        filas.append(f"| {n} | `{c.nombre}`: {_celda(c.descripcion, 60)} | `{_celda(c.llamada, 60)}` | {esperado} | [{c.fuente.split()[0]}] |")
    return "\n".join(filas)


def tabla_cambios(datos: DatosRevision) -> str:
    if not datos.cambios:
        return "No se propone refactorización: el fichero no tiene incumplimientos detectados."
    filas = ["| Orden | Cambio | Líneas | Regla | Sección | Fuente |", "| --- | --- | --- | --- | --- | --- |"]
    for n, c in enumerate(datos.cambios, 1):
        lineas = ", ".join(str(l) for l in c["lineas"])
        filas.append(f"| {n} | {c['accion']} | {lineas} | `{c['regla']}` | §{c['seccion']} | [{F_GUIA}] §{c['seccion']} |")
    return "\n".join(filas)


COMMITS = {  # regla → mensaje de commit (tipos permitidos por la §7)
    "sintaxis": "fix: corrige el error de sintaxis",
    "float_importe": "refactor: importes con Decimal y redondeo ROUND_HALF_UP",
    "except_generico": "refactor: logging y excepciones concretas",
    "print": "refactor: logging y excepciones concretas",
    "tipos": "refactor: anotaciones de tipo y docstrings",
    "docstring": "refactor: anotaciones de tipo y docstrings",
    "nombre_corto": "refactor: nombres del negocio sin abreviaturas",
    "import_asterisco": "chore: imports explícitos, comparaciones y formato con black",
    "comparacion_constante": "chore: imports explícitos, comparaciones y formato con black",
    "longitud": "chore: imports explícitos, comparaciones y formato con black",
}


def lista_commits(datos: DatosRevision) -> str:
    mensajes = [f"test: pruebas de caracterización de {Path(datos.ruta).name}"]
    for cambio in datos.cambios:
        mensaje = COMMITS.get(cambio["regla"], "refactor: cambios de estilo")
        if mensaje not in mensajes:
            mensajes.append(mensaje)
    return "\n".join(f"{n}. `{m}`" for n, m in enumerate(mensajes, 1))


def lista_fuentes(datos: DatosRevision) -> str:
    citadas = sorted({i.seccion for i in datos.incumplimientos} | {6, 7})
    lineas = [f"- [{clave}] {texto}" for clave, texto in datos.fuentes.items()]
    lineas.append(f"- Secciones de [{F_GUIA}] citadas: " + "; ".join(f"§{n} {datos.secciones_guia[n]}" for n in citadas))
    return "\n".join(lineas)


# ---------------------------------------------------------------- documento
def componer(datos: DatosRevision, redaccion: Redaccion, modelo: str, fecha: str) -> str:
    """Rellena la plantilla. Determinista: los mismos datos y la misma redacción dan el mismo documento."""
    resultado = datos.resultado_pruebas
    valores = {
        "ruta": datos.ruta, "lineas_codigo": datos.lineas_codigo, "num_funciones": len(datos.funciones),
        "huella_fichero": datos.huella_fichero, "version_guia": datos.version_guia,
        "total_incumplimientos": len(datos.incumplimientos), "total_pruebas": len(datos.pruebas),
        "resumen_pruebas": resultado["resumen"], "estado_pruebas": "✅ pasan" if resultado["exito"] else "❌ fallan",
        "fecha": fecha, "modelo": modelo, "huella_prompt": huella_prompt(),
        "tabla_secciones": tabla_secciones(datos), "tabla_incumplimientos": tabla_incumplimientos(datos),
        "tabla_pruebas": tabla_pruebas(datos), "tabla_cambios": tabla_cambios(datos),
        "codigo_pruebas": datos.codigo_pruebas.rstrip(), "commits": lista_commits(datos),
        "lista_fuentes": lista_fuentes(datos),
        "redaccion_resumen": redaccion.resumen,
        "redaccion_incumplimientos": redaccion.explicacion_incumplimientos,
        "redaccion_pruebas": redaccion.explicacion_pruebas,
        "redaccion_refactorizacion": redaccion.explicacion_refactorizacion,
    }
    return Template(PLANTILLA.read_text(encoding="utf-8")).substitute(valores)


def nombre_salida(ruta: str) -> str:
    return "revision_" + Path(ruta).stem


def generar(ruta: str, modelo: str | None = None, carpeta: Path = SALIDAS) -> dict[str, Any]:
    """Pipeline completo de una entrada. Guarda el ``.md`` y un ``.json`` con los datos, la redacción, el modelo y la
    huella del prompt (trazabilidad). Devuelve ese registro."""
    modelo = modelo or llm.MODELO_CHAT
    datos = analizar(ruta)
    redaccion = redactar(datos, modelo)
    metricas = {"segundos": round(llm.ultima_llamada.segundos, 1), "tokens_entrada": llm.ultima_llamada.tokens_entrada,
                "tokens_salida": llm.ultima_llamada.tokens_salida}
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M")
    documento = componer(datos, redaccion, modelo, fecha)
    carpeta.mkdir(parents=True, exist_ok=True)
    base = carpeta / nombre_salida(ruta)
    registro = {"ruta": ruta, "documento": f"{base.name}.md", "modelo": modelo, "huella_prompt": huella_prompt(),
                "fecha": fecha, "metricas_llm": metricas, "datos": datos.a_dict(), "redaccion": redaccion.model_dump()}
    base.with_suffix(".md").write_text(documento, encoding="utf-8")
    base.with_suffix(".json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    return registro | {"texto": documento}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("rutas", nargs="*", help="Ficheros a revisar (tarifas/... o documental/entradas/...)")
    parser.add_argument("--todas", action="store_true", help="Las cinco entradas de la práctica")
    parser.add_argument("--modelo", default=None)
    argumentos = parser.parse_args()
    for ruta in (ENTRADAS if argumentos.todas else argumentos.rutas):
        registro = generar(ruta, argumentos.modelo)
        print(f"{ruta} -> salidas/{registro['documento']} ({registro['metricas_llm']['segundos']} s)")


if __name__ == "__main__":
    main()
