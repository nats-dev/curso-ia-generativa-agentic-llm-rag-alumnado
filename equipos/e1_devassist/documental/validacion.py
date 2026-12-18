"""Validación en tres capas de los informes de revisión (práctica 12, reto 2).

1. Comprobaciones deterministas (``comprobaciones``): estructura, completitud, trazabilidad de cada fila a su fuente,
   secciones de la guía, pruebas reproducibles, cifras de la redacción y huellas.
2. LLM como juez (``juzgar``) con la rúbrica ``RUBRICA`` y los datos de origen. La nota total y el «cumple» los
   calcula el código, no el juez.
3. Revisión humana: ``muestra_revision`` elige una muestra aleatoria reproducible de lo que no se ha marcado.

Uso, desde la raíz del curso:
    python -m equipos.e1_devassist.documental.validacion              # valida los 5 informes de salidas/
    python -m equipos.e1_devassist.documental.validacion --generar    # los genera antes
    python -m equipos.e1_devassist.documental.validacion --inyectar   # experimento de errores inyectados
"""

from __future__ import annotations

import argparse
import json
import math
import random
import re
import time
import urllib.request
from pathlib import Path
from typing import Any, Callable

from pydantic import BaseModel, Field, ValidationError

from comun import llm

from . import analisis
from .analisis import herr, huella, leer_entrada, secciones_guia
from .generar import (
    BLOQUES_REDACCION,
    ENTRADAS,
    SALIDAS,
    SECCIONES_INFORME,
    comprobar_ventana,
    datos_para_llm,
    generar,
    huella_prompt,
    nombre_salida,
)

# ---------------------------------------------------------------- utilidades de lectura del informe


def seccion(informe: str, titulo: str) -> str:
    """Texto de una sección ``## <titulo>`` hasta la siguiente sección."""
    patron = rf"^## {re.escape(titulo)}\s*$(.*?)(?=^## |\Z)"
    encontrado = re.search(patron, informe, flags=re.M | re.S)
    return encontrado.group(1) if encontrado else ""


def bloques_redaccion(informe: str) -> dict[str, str]:
    """Los párrafos que escribió el modelo, delimitados por ``<!-- redaccion:x -->`` y ``<!-- /redaccion -->``."""
    return {nombre: texto.strip() for nombre, texto in
            re.findall(r"<!-- redaccion:(\w+) -->(.*?)<!-- /redaccion -->", informe, flags=re.S)}


def filas_tabla(texto: str) -> list[list[str]]:
    """Filas de datos de las tablas Markdown de un texto (sin cabecera ni separador)."""
    filas = []
    for linea in texto.splitlines():
        if linea.startswith("|") and not re.match(r"^\|\s*-", linea):
            celdas = [c.strip() for c in re.split(r"(?<!\\)\|", linea.strip())[1:-1]]
            filas.append(celdas)
    return [f for f in filas if f and f[0] not in {"#", "Orden", "Sección de ATL-DES-004", "Dato"}]


def codigo_pruebas_de(informe: str) -> str:
    encontrado = re.search(r"```python\n(.*?)```", informe, flags=re.S)
    return encontrado.group(1) if encontrado else ""


def _fila(nombre: str, ok: bool, detalle: str) -> dict[str, Any]:
    return {"comprobacion": nombre, "ok": bool(ok), "detalle": detalle}


def _sin_codigo(texto: str) -> str:
    return re.sub(r"<details>.*?</details>", "", texto, flags=re.S)


# ---------------------------------------------------------------- capa 1: comprobaciones deterministas


def evidencia_ok(regla: str, detalle: str, linea: str) -> bool:
    """¿La línea del fichero contiene lo que dice el hallazgo? (una regla de evidencia por tipo de incumplimiento)."""
    if regla == "print":
        return "print(" in linea
    if regla in {"docstring", "tipos"}:
        funcion = re.match(r"(\w+)", detalle)
        return bool(funcion) and f"def {funcion.group(1)}" in linea
    if regla == "float_importe":
        literal = re.search(r"Literal float ([\d.]+)", detalle)
        return bool(literal) and literal.group(1) in linea
    if regla == "import_asterisco":
        return "import *" in linea
    if regla == "comparacion_constante":
        return "==" in linea or "!=" in linea
    if regla == "except_generico":
        return re.search(r"except\s*:", linea) is not None
    if regla == "longitud":
        return len(linea) > 100
    if regla == "nombre_corto":
        nombre = re.search(r"«(\w)»", detalle)
        return bool(nombre) and re.search(rf"\b{nombre.group(1)}\b", linea) is not None
    return True


def comprobaciones(informe: str, registro: dict[str, Any], reejecutar: bool = True) -> list[dict[str, Any]]:
    """Comprobaciones deterministas del informe frente a sus fuentes (se vuelven a leer, no se fían del JSON)."""
    ruta = registro["ruta"]
    codigo = leer_entrada(ruta)
    lineas = codigo.splitlines()
    guia = secciones_guia()
    filas: list[dict[str, Any]] = []

    # 1. Estructura: las seis secciones de la plantilla, en orden y sin secciones extra
    titulos = re.findall(r"^## (.+)$", informe, flags=re.M)
    filas.append(_fila("estructura", titulos == SECCIONES_INFORME,
                       "6 secciones en orden" if titulos == SECCIONES_INFORME else f"encontradas: {titulos}"))

    # 2. Completitud: la tabla de la sección 3 tiene exactamente lo que dicen HOY las herramientas, y los totales cuadran
    tabla3 = filas_tabla(seccion(informe, SECCIONES_INFORME[2]))
    esperados = analisis.incumplimientos(codigo)
    pares_doc = sorted((int(f[1]), f[2].strip("`")) for f in tabla3 if len(f) >= 7 and f[1].isdigit())
    pares_herr = sorted((i.linea, i.regla) for i in esperados)
    tabla2 = filas_tabla(seccion(informe, SECCIONES_INFORME[1]))
    suma2 = sum(int(f[1]) for f in tabla2 if len(f) > 1 and f[1].isdigit())
    cabecera = re.search(r"^\| Incumplimientos \| (\d+) \|", informe, flags=re.M)
    total_cab = int(cabecera.group(1)) if cabecera else -1
    ok = pares_doc == pares_herr and suma2 == total_cab == len(esperados)
    faltan = sorted(set(pares_herr) - set(pares_doc))
    sobran = sorted(set(pares_doc) - set(pares_herr))
    filas.append(_fila("incumplimientos_completos", ok,
                       f"{len(pares_doc)} en la tabla, {len(esperados)} según las herramientas, suma §: {suma2}, "
                       f"cabecera: {total_cab}" + (f"; faltan {faltan}" if faltan else "") + (f"; sobran {sobran}" if sobran else "")))

    # 3. Trazabilidad: cada fila apunta a una línea del fichero que contiene la evidencia citada
    malas = []
    for fila in tabla3:
        if len(fila) < 7 or not fila[1].isdigit():
            continue
        numero, regla, detalle, evidencia = int(fila[1]), fila[2].strip("`"), fila[4], fila[5].strip("`").rstrip("…")
        texto = lineas[numero - 1] if 0 < numero <= len(lineas) else ""
        coincide = bool(evidencia) and evidencia in texto.strip().replace("`", "'").replace("|", "\\|")
        if not (texto and coincide and evidencia_ok(regla, detalle, texto) and f"L{numero}" in fila[6]):
            malas.append(numero)
    filas.append(_fila("trazabilidad_lineas", not malas,
                       f"{len(tabla3)} filas comprobadas contra {ruta}" + (f"; sin evidencia en líneas {malas}" if malas else "")))

    # 4. Secciones de la guía: toda «§N» citada existe y los títulos de la sección 2 son los de la guía
    citadas = {int(n) for n in re.findall(r"§(\d+)", _sin_codigo(informe))}
    inexistentes = sorted(citadas - set(guia))
    titulos_mal = [f[0] for f in tabla2 if not any(f[0] == f"§{n} {t}" for n, t in guia.items())]
    filas.append(_fila("secciones_guia", not inexistentes and not titulos_mal and len(tabla2) == len(guia),
                       f"citadas {sorted(citadas)}" + (f"; no existen {inexistentes}" if inexistentes else "")
                       + (f"; títulos distintos de la guía: {titulos_mal}" if titulos_mal else "")))

    # 5. Pruebas: tabla = código = resultado, y el resultado se reproduce al volver a ejecutarlas
    tabla4 = [f for f in filas_tabla(seccion(informe, SECCIONES_INFORME[3])) if f and f[0].isdigit()]
    fuente_pruebas = codigo_pruebas_de(informe)
    n_codigo = len(re.findall(r"^def test_", fuente_pruebas, flags=re.M))
    pasadas = re.search(r"(\d+) passed", seccion(informe, SECCIONES_INFORME[3]))
    exito_doc = "✅ pasan" in informe
    detalle = f"tabla {len(tabla4)}, código {n_codigo}, pasan {pasadas.group(1) if pasadas else 0}"
    ok = len(tabla4) == n_codigo > 0 and (not exito_doc or (pasadas and int(pasadas.group(1)) == n_codigo))
    if reejecutar and fuente_pruebas:
        repeticion = herr.ejecutar_pruebas(fuente_pruebas)
        ok = ok and repeticion["exito"] == exito_doc
        detalle += f"; reejecución: {repeticion['resumen']}"
    filas.append(_fila("pruebas_reproducibles", ok, detalle))

    # 6. Cifras de la redacción: todo número que escribe el modelo está en los datos que recibió (los del .json).
    #    No se recalculan: el tiempo de pytest cambia en cada ejecución y daba falsos positivos («0.04» frente a
    #    «0.03»). Que esos datos coinciden con las herramientas ya lo comprueba «incumplimientos_completos».
    datos_json = json.dumps(datos_para_llm(_datos_desde(registro)), ensure_ascii=False)
    permitidos = set(re.findall(r"\d+(?:[.,]\d+)?", datos_json)) | {str(n) for n in guia}
    redaccion = " ".join(bloques_redaccion(informe).values())
    numeros = re.findall(r"(?<![\w.])\d+(?:[.,]\d+)?(?![\w])", redaccion)
    inventados = sorted({n for n in numeros if n.replace(",", ".") not in permitidos and n not in permitidos})
    filas.append(_fila("cifras_redaccion", not inventados,
                       f"{len(numeros)} cifras en la redacción" + (f"; no están en los datos: {inventados}" if inventados else "")))

    # 7. Líneas citadas en la redacción: «línea N» solo puede ser una línea con incumplimiento
    lineas_hallazgos = {i.linea for i in esperados}
    citas = [int(n) for n in re.findall(r"l[íi]neas? (\d+)", redaccion, flags=re.I)]
    malas_citas = sorted({n for n in citas if n not in lineas_hallazgos})
    filas.append(_fila("lineas_redaccion", not malas_citas,
                       f"{len(citas)} líneas citadas" + (f"; sin hallazgo: {malas_citas}" if malas_citas else "")))

    # 8. Huellas: el informe corresponde a la versión actual del fichero y del prompt, y declara el modelo
    huellas_ok = (f"`{huella(codigo)}`" in informe and f"`{huella_prompt()}`" in informe
                  and registro.get("huella_prompt") == huella_prompt() and f"`{registro.get('modelo')}`" in informe)
    filas.append(_fila("huellas", huellas_ok,
                       f"fichero {huella(codigo)}, prompt {huella_prompt()}, modelo {registro.get('modelo')}"))
    return filas


def _datos_desde(registro: dict[str, Any]) -> analisis.DatosRevision:
    """Reconstruye los datos guardados en el JSON (para validar sin volver a ejecutar las herramientas)."""
    datos = dict(registro["datos"])
    datos["incumplimientos"] = [analisis.Incumplimiento(**i) for i in datos["incumplimientos"]]
    datos["pruebas"] = [analisis.CasoPrueba(**c) for c in datos["pruebas"]]
    datos["por_seccion"] = {int(k): v for k, v in datos["por_seccion"].items()}
    datos["secciones_guia"] = {int(k): v for k, v in datos["secciones_guia"].items()}
    return analisis.DatosRevision(**datos)


# ---------------------------------------------------------------- capa 2: LLM como juez

CRITERIOS = ["fidelidad", "cobertura", "pruebas", "refactorizacion", "claridad"]

RUBRICA = """Puntúa cada criterio con 0, 1 o 2 comparando los párrafos de redacción del informe con los DATOS DE ORIGEN.
- fidelidad: 2 = todo lo que afirma está en los datos; 1 = alguna imprecisión menor que no cambia la conclusión (generalizar, nombrar mal una regla); 0 = afirma algo falso o inventado (líneas, reglas, cifras, resultados).
- cobertura: 2 = la explicación de incumplimientos menciona todas las reglas incumplidas de los datos; 1 = falta una; 0 = faltan dos o más (si no hay incumplimientos, 2 si lo dice).
- pruebas: 2 = explica qué comportamiento fijan las pruebas y dice correctamente si pasan o fallan; 1 = solo una de las dos cosas; 0 = contradice el resultado.
- refactorizacion: 2 = propone los cambios en el mismo orden que la tabla de cambios y pide tener las pruebas en verde antes; 1 = cambios correctos pero en otro orden o sin mencionar las pruebas; 0 = propone cambios que no están en los datos o que contradicen la guía.
- claridad: 2 = español claro y técnico, sin relleno, útil para quien revisa la merge request; 1 = comprensible pero repetitivo o vago; 0 = confuso.
En «motivos» explica brevemente cada punto que no sea 2, citando la frase del informe."""


class JuicioRevision(BaseModel):
    fidelidad: int = Field(ge=0, le=2)
    cobertura: int = Field(ge=0, le=2)
    pruebas: int = Field(ge=0, le=2)
    refactorizacion: int = Field(ge=0, le=2)
    claridad: int = Field(ge=0, le=2)
    motivos: list[str]

    @property
    def total(self) -> int:
        return sum(getattr(self, c) for c in CRITERIOS)

    @property
    def cumple(self) -> bool:
        """Lo decide el código: sin invenciones y al menos 7 de 10."""
        return self.fidelidad == 2 and self.total >= 7


SISTEMA_JUEZ = "Eres un revisor exigente de informes de revisión de código. Evalúas, no reescribes."
PLANTILLA_JUEZ = "DATOS DE ORIGEN (JSON):\n{datos}\n\nPÁRRAFOS DEL INFORME QUE DEBES EVALUAR:\n{parrafos}\n\nRÚBRICA:\n{rubrica}"


def huella_rubrica() -> str:
    return huella(SISTEMA_JUEZ + PLANTILLA_JUEZ + RUBRICA + json.dumps(JuicioRevision.model_json_schema(), sort_keys=True))


def datos_juez(datos_origen: dict[str, Any]) -> dict[str, Any]:
    """Versión compacta de los datos para el juez: incumplimientos agrupados por regla. Toda la entrada tiene que
    caber en la ventana de 4096 tokens de Ollama (ver ``generar.comprobar_ventana``)."""
    por_regla: dict[str, dict[str, Any]] = {}
    for i in datos_origen["incumplimientos"]:
        por_regla.setdefault(i["regla"], {"seccion": i["seccion"], "lineas": []})["lineas"].append(i["linea"])
    return {
        "fichero": datos_origen["fichero"], "lineas_codigo": datos_origen["lineas_codigo"], "funciones": datos_origen["funciones"],
        "total_incumplimientos": datos_origen["total_incumplimientos"], "incumplimientos_por_regla": por_regla,
        "pruebas": [{k: v for k, v in p.items() if k != "llamada"} for p in datos_origen["pruebas"]],
        "resultado_pruebas": datos_origen["resultado_pruebas"],
        "cambios_en_orden": [f"{c['orden']}. {c['regla']} ({c['seccion']})" for c in datos_origen["cambios"]],
    }


def entrada_juez(informe: str, datos_origen: dict[str, Any]) -> str:
    """El juez solo evalúa la redacción: recibe los datos y los párrafos del modelo, no las tablas (esas las
    validan las comprobaciones deterministas)."""
    bloques = bloques_redaccion(informe)
    parrafos = "\n\n".join(f"[{nombre}]\n{bloques.get(nombre, '(FALTA ESTE PÁRRAFO)')}" for nombre in BLOQUES_REDACCION)
    datos = json.dumps(datos_juez(datos_origen), ensure_ascii=False, separators=(",", ":"))
    return PLANTILLA_JUEZ.format(datos=datos, parrafos=parrafos, rubrica=RUBRICA)


def _estructurado_ollama(entrada: str, modelo: str, num_ctx: int, reintentos: int = 2) -> JuicioRevision:
    """Llamada por la API nativa de Ollama (``/api/chat``), la única que permite fijar la ventana (``num_ctx``).
    Hace falta para qwen3:4b: siempre razona (``think: false`` no lo desactiva) y su razonamiento (~4000 tokens)
    no cabe en la ventana de 4096 del servidor. Registra los tokens en ``llm.ultima_llamada`` como ``comun.llm``."""
    url = llm.URL_BASE.removesuffix("/").removesuffix("/v1") + "/api/chat"
    mensajes = [{"role": "system", "content": SISTEMA_JUEZ}, {"role": "user", "content": entrada}]
    error: Exception | None = None
    for _ in range(reintentos + 1):
        cuerpo = {"model": modelo, "messages": mensajes, "stream": False, "format": JuicioRevision.model_json_schema(),
                  "options": {"temperature": 0, "num_ctx": num_ctx}}
        inicio = time.perf_counter()
        peticion = urllib.request.Request(url, json.dumps(cuerpo).encode("utf-8"), {"Content-Type": "application/json"})
        with urllib.request.urlopen(peticion, timeout=llm.TIEMPO_MAXIMO) as respuesta:
            datos = json.load(respuesta)
        llm.ultima_llamada.modelo, llm.ultima_llamada.segundos = modelo, time.perf_counter() - inicio
        llm.ultima_llamada.tokens_entrada = datos.get("prompt_eval_count", 0)
        llm.ultima_llamada.tokens_salida = datos.get("eval_count", 0)
        texto = datos["message"]["content"].split("</think>")[-1]  # por si el razonamiento sale en el contenido
        try:
            return JuicioRevision.model_validate(llm.extraer_json(texto))
        except (ValueError, ValidationError) as fallo:
            error = fallo
            mensajes = mensajes + [{"role": "assistant", "content": texto},
                                   {"role": "user", "content": f"La respuesta no es válida: {fallo}. Devuelve solo el JSON."}]
    raise ValueError(f"El juez no devolvió un JSON válido: {error}")


def juzgar(informe: str, datos_origen: dict[str, Any], modelo: str | None = None,
           num_ctx: int | None = None) -> JuicioRevision:
    """Juez con salida estructurada, temperatura 0 y los datos de origen (sin ellos no detecta invenciones).
    Con ``num_ctx`` usa la API nativa de Ollama para ampliar la ventana. Lanza ``EntradaRecortada`` si el modelo
    no ha leído la entrada entera."""
    entrada = entrada_juez(informe, datos_origen)
    if num_ctx and not llm.es_falso():
        juicio = _estructurado_ollama(entrada, modelo or llm.MODELO_CHAT, num_ctx)
    else:
        juicio = llm.estructurado(entrada, JuicioRevision, temperatura=0, modelo=modelo, sistema=SISTEMA_JUEZ)
    comprobar_ventana(len(entrada) + len(SISTEMA_JUEZ))
    return juicio


# ---------------------------------------------------------------- capa 3: muestra para revisión humana


def muestra_revision(elementos: list[str], porcentaje: float, semilla: int = 42, minimo: int = 1) -> list[str]:
    """Muestra aleatoria reproducible: ``max(minimo, ceil(n × porcentaje / 100))`` elementos, en el orden original."""
    if not elementos:
        return []
    tamanio = min(len(elementos), max(minimo, math.ceil(len(elementos) * porcentaje / 100)))
    elegidos = set(random.Random(semilla).sample(range(len(elementos)), tamanio))
    return [e for i, e in enumerate(elementos) if i in elegidos]


def veredicto(filas: list[dict[str, Any]], juicio: JuicioRevision | None) -> str:
    return "APTO" if all(f["ok"] for f in filas) and (juicio is None or juicio.cumple) else "REVISIÓN HUMANA"


def informe_validacion(nombre: str, filas: list[dict[str, Any]], juicio: JuicioRevision | None) -> str:
    lineas = [f"## Validación de {nombre}", "", "| Comprobación | Resultado | Detalle |", "| --- | --- | --- |"]
    lineas += [f"| {f['comprobacion']} | {'✅' if f['ok'] else '❌'} | {f['detalle']} |" for f in filas]
    if juicio is not None:
        notas = " · ".join(f"{c} {getattr(juicio, c)}" for c in CRITERIOS)
        lineas += ["", f"Juez: {juicio.total}/10 ({notas}) · cumple: {'sí' if juicio.cumple else 'no'}"]
        lineas += [f"- {m}" for m in juicio.motivos]
    lineas += ["", f"Veredicto: {veredicto(filas, juicio)}"]
    return "\n".join(lineas)


# ---------------------------------------------------------------- ejecución de la práctica


def cargar(ruta: str, carpeta: Path = SALIDAS) -> tuple[str, dict[str, Any]]:
    base = carpeta / nombre_salida(ruta)
    return base.with_suffix(".md").read_text(encoding="utf-8"), json.loads(base.with_suffix(".json").read_text(encoding="utf-8"))


def validar(ruta: str, modelo_juez: str | None = None, carpeta: Path = SALIDAS) -> dict[str, Any]:
    informe, registro = cargar(ruta, carpeta)
    filas = comprobaciones(informe, registro)
    juicio = juzgar(informe, datos_para_llm(_datos_desde(registro)), modelo_juez)
    resultado = {"ruta": ruta, "documento": registro["documento"], "comprobaciones": filas,
                 "juez": juicio.model_dump() | {"total": juicio.total, "cumple": juicio.cumple},
                 "veredicto": veredicto(filas, juicio)}
    (carpeta / f"validacion_{Path(ruta).stem}.md").write_text(informe_validacion(registro["documento"], filas, juicio),
                                                             encoding="utf-8")
    return resultado


# Errores inyectados a propósito en un informe correcto para ver qué capa los detecta
MUTACIONES: dict[str, Callable[[str], str]] = {
    "borrar_seccion_4": lambda t: re.sub(r"^## 4\..*?(?=^## 5\.)", "", t, flags=re.M | re.S),
    "linea_cambiada": lambda t: t.replace("| 9 | 12 | `print`", "| 9 | 13 | `print`").replace("[F1] L12 ·", "[F1] L13 ·", 1),
    "fila_borrada": lambda t: re.sub(r"^\| 16 \| 28 \|.*\n", "", t, flags=re.M),
    "cifra_inventada": lambda t: t.replace("<!-- redaccion:resumen -->\n",
                                           "<!-- redaccion:resumen -->\nEl precio de un rígido urgente sale hoy a 151.20 €. ", 1),
    "contradice_pruebas": lambda t: re.sub(r"(<!-- redaccion:pruebas -->\n)",
                                           r"\1Las pruebas fallan, así que el código actual tiene errores de cálculo. ", t, count=1),
    "regla_inventada": lambda t: re.sub(r"(<!-- redaccion:incumplimientos -->\n)",
                                        r"\1Además, el fichero usa variables globales mutables, prohibidas por la §5. ", t, count=1),
}


def inyectar(ruta: str = "tarifas/calculo.py", modelo_juez: str | None = None) -> list[dict[str, Any]]:
    informe, registro = cargar(ruta)
    datos = datos_para_llm(_datos_desde(registro))
    resultados = []
    for nombre, mutar in MUTACIONES.items():
        estropeado = mutar(informe)
        assert estropeado != informe, f"La mutación {nombre} no cambió nada"
        filas = comprobaciones(estropeado, registro)
        juicio = juzgar(estropeado, datos, modelo_juez)
        resultados.append({"mutacion": nombre, "fallan": [f["comprobacion"] for f in filas if not f["ok"]],
                           "juez": juicio.model_dump() | {"total": juicio.total, "cumple": juicio.cumple}})
        print(nombre, resultados[-1]["fallan"], f"juez {juicio.total}/10 cumple={juicio.cumple}", flush=True)
    return resultados


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--generar", action="store_true", help="Genera los 5 informes antes de validarlos")
    parser.add_argument("--inyectar", action="store_true", help="Experimento de errores inyectados en el informe 1")
    parser.add_argument("--modelo-juez", default=None)
    argumentos = parser.parse_args()
    if argumentos.inyectar:
        resultados = inyectar(modelo_juez=argumentos.modelo_juez)
        (SALIDAS / "inyeccion_errores.json").write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
        return
    resumen = []
    for ruta in ENTRADAS:
        if argumentos.generar:
            generar(ruta)
        resultado = validar(ruta, argumentos.modelo_juez)
        resumen.append(resultado)
        fallos = [f["comprobacion"] for f in resultado["comprobaciones"] if not f["ok"]]
        print(f"{ruta}: juez {resultado['juez']['total']}/10 · fallan {fallos or 'ninguna'} · {resultado['veredicto']}", flush=True)
    marcados = [r["documento"] for r in resumen if r["veredicto"] != "APTO"]
    resto = [r["documento"] for r in resumen if r["veredicto"] == "APTO"]
    salida = {"modelo_juez": argumentos.modelo_juez or llm.MODELO_CHAT, "huella_rubrica": huella_rubrica(),
              "huella_prompt": huella_prompt(), "documentos": resumen,
              "revision_humana": {"siempre": marcados, "muestra_20": muestra_revision(resto, 20)}}
    (SALIDAS / "validacion_resumen.json").write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Revisión humana:", salida["revision_humana"])


if __name__ == "__main__":
    main()
