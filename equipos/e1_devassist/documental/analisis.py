"""Parte determinista del pipeline: todos los datos y cifras del informe de revisión salen de aquí.

- Incumplimientos: ``comprobar_estilo`` (herramienta del reto) + una comprobación propia de nombres (§2).
- Cada regla se asigna por código a su sección de la guía ATL-DES-004 (leída del propio fichero de la guía).
- Pruebas de caracterización: los casos están en ``casos_prueba.json``; el valor esperado se obtiene ejecutando
  el código actual (y ``calcular_tarifa`` para ``tarifas/calculo.py``) y se ejecutan con ``ejecutar_pruebas``.

El LLM no interviene en este módulo.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import importlib
import importlib.util
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from decimal import Decimal
from pathlib import Path
from types import ModuleType
from typing import Any

DIR_DOCUMENTAL = Path(__file__).resolve().parent
DIR_EQUIPO = DIR_DOCUMENTAL.parent
RAIZ = DIR_EQUIPO.parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from equipos.e1_devassist import herramientas as herr  # noqa: E402

GUIA = RAIZ / "datos" / "atlantica" / "documentos" / "04_guia_estilo_python.md"
NOMBRE_GUIA = "04_guia_estilo_python.md"
CASOS = DIR_DOCUMENTAL / "casos_prueba.json"

# Fuentes del informe: identificador corto → descripción (se citan en cada fila como [F1], [F2]...)
F_FICHERO, F_GUIA, F_ESTILO, F_NOMBRES, F_PRUEBAS, F_TARIFA, F_EJECUCION = "F1", "F2", "F3", "F4", "F5", "F6", "F7"

# Regla → (sección de la guía, acción de refactorización, prioridad). La prioridad ordena la propuesta:
# primero lo que puede cambiar resultados (importes, errores), después tipos y documentación, al final el formato.
REGLAS: dict[str, tuple[int, str, int]] = {
    "sintaxis": (1, "Corregir el error de sintaxis antes de cualquier otro cambio", 0),
    "float_importe": (4, "Representar los importes con `decimal.Decimal` y redondear con `ROUND_HALF_UP` solo al final", 1),
    "except_generico": (5, "Capturar la excepción concreta (por ejemplo `KeyError`) en lugar de `except:`", 2),
    "print": (5, "Sustituir `print` por `logger = logging.getLogger(__name__)`", 3),
    "tipos": (3, "Añadir anotaciones de tipo a parámetros y retorno", 4),
    "docstring": (3, "Añadir docstring en español con estilo Google (`Args:`, `Returns:`, `Raises:`)", 5),
    "nombre_corto": (2, "Renombrar con nombres del negocio en español y sin abreviaturas", 6),
    "import_asterisco": (1, "Importar explícitamente los nombres usados (ruff F403)", 7),
    "comparacion_constante": (1, "Usar `is None` / `is not None` o la condición directa (ruff E711/E712)", 8),
    "longitud": (1, "Reformatear con `black` a 100 caracteres por línea", 9),
}


@dataclass
class Incumplimiento:
    linea: int
    regla: str
    detalle: str
    seccion: int
    herramienta: str  # comprobar_estilo o comprobacion_nombres
    evidencia: str  # la línea del código tal cual (para la trazabilidad)


@dataclass
class CasoPrueba:
    nombre: str
    funcion: str
    llamada: str
    descripcion: str
    esperado: str | None  # repr del valor que devuelve hoy el código
    lanza: str | None
    fuente: str  # ejecución del código actual o calcular_tarifa


@dataclass
class DatosRevision:
    ruta: str
    huella_fichero: str
    lineas_codigo: int
    funciones: list[str]
    incumplimientos: list[Incumplimiento]
    por_seccion: dict[int, int]
    secciones_guia: dict[int, str]
    version_guia: str
    pruebas: list[CasoPrueba]
    codigo_pruebas: str
    resultado_pruebas: dict[str, Any]
    cambios: list[dict[str, Any]]
    fuentes: dict[str, str] = field(default_factory=dict)

    def a_dict(self) -> dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------- utilidades
def huella(texto: str) -> str:
    """Huella corta (12 caracteres de SHA-256) para fijar versiones de ficheros y prompts."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:12]


def secciones_guia(texto: str | None = None) -> dict[int, str]:
    """Secciones normativas de la guía (``## 4. Importes y cálculos monetarios`` → {4: "Importes y ..."}).
    La sección «Ejemplo» no es una norma y se excluye."""
    texto = texto if texto is not None else GUIA.read_text(encoding="utf-8")
    return {int(n): titulo.strip() for n, titulo in re.findall(r"^## (\d+)\. (.+)$", texto, flags=re.M)
            if titulo.strip().lower() != "ejemplo"}


def version_guia(texto: str | None = None) -> str:
    texto = texto if texto is not None else GUIA.read_text(encoding="utf-8")
    codigo = re.search(r"^codigo:\s*(\S+)", texto, flags=re.M)
    version = re.search(r"^version:\s*(\S+)", texto, flags=re.M)
    return f"{codigo.group(1) if codigo else '¿?'} v{version.group(1) if version else '¿?'}"


def leer_entrada(ruta: str) -> str:
    """Lee la entrada: rutas ``tarifas/...`` con la herramienta ``leer_fichero`` (solo lectura) y rutas
    ``documental/...`` desde la carpeta del equipo."""
    if ruta.startswith("documental/"):
        return (DIR_EQUIPO / ruta).read_text(encoding="utf-8")
    return herr.leer_fichero(ruta)


def es_del_repositorio(ruta: str) -> bool:
    return not ruta.startswith("documental/")


# ---------------------------------------------------------------- incumplimientos
def comprobar_nombres(codigo: str) -> list[dict[str, Any]]:
    """Comprobación propia de la §2 (no la hace ``comprobar_estilo``): nombres de una letra en parámetros,
    asignaciones y bucles ``for``. Se permiten en comprensiones, como dice la guía."""
    try:
        arbol = ast.parse(codigo)
    except SyntaxError:
        return []
    en_comprension: set[int] = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.comprehension):
            en_comprension.update(id(n) for n in ast.walk(nodo.target))
    lineas_por_nombre: dict[str, set[int]] = {}
    for nodo in ast.walk(arbol):
        nombre = None
        if isinstance(nodo, ast.arg):
            nombre = nodo.arg
        elif isinstance(nodo, ast.Name) and isinstance(nodo.ctx, ast.Store) and id(nodo) not in en_comprension:
            nombre = nodo.id
        if nombre and len(nombre) == 1 and nombre != "_":
            lineas_por_nombre.setdefault(nombre, set()).add(nodo.lineno)
    problemas = []
    for nombre, lineas in lineas_por_nombre.items():
        primera, *resto = sorted(lineas)
        detalle = f"Nombre de una letra «{nombre}»"
        if resto:
            detalle += " (se reasigna en " + ", ".join(f"L{n}" for n in resto) + ")"
        problemas.append({"linea": primera, "regla": "nombre_corto", "detalle": detalle})
    return problemas


def incumplimientos(codigo: str) -> list[Incumplimiento]:
    """Hallazgos de ``comprobar_estilo`` más la comprobación de nombres, con su sección y la línea de evidencia."""
    lineas = codigo.splitlines()
    # Desde la S14 comprobar_estilo también marca los nombres de una letra; aquí se usa la comprobación propia,
    # que los agrupa por nombre, para que el informe de la P12 no los cuente dos veces.
    filas = [(p, "comprobar_estilo") for p in herr.comprobar_estilo(codigo) if p["regla"] != "nombre_corto"]
    filas += [(p, "comprobacion_nombres") for p in comprobar_nombres(codigo)]
    resultado = []
    for problema, herramienta in filas:
        regla = problema["regla"]
        numero = int(problema["linea"] or 0)
        evidencia = lineas[numero - 1].strip() if 0 < numero <= len(lineas) else ""
        resultado.append(Incumplimiento(numero, regla, str(problema["detalle"]), REGLAS.get(regla, (1, "", 99))[0],
                                        herramienta, evidencia))
    return sorted(resultado, key=lambda i: (i.linea, i.regla, i.detalle))


def cambios_propuestos(hallazgos: list[Incumplimiento]) -> list[dict[str, Any]]:
    """Propuesta de refactorización por código: una fila por regla incumplida, ordenada por prioridad."""
    por_regla: dict[str, list[int]] = {}
    for hallazgo in hallazgos:
        por_regla.setdefault(hallazgo.regla, [])
        if hallazgo.linea not in por_regla[hallazgo.regla]:
            por_regla[hallazgo.regla].append(hallazgo.linea)
    filas = []
    for regla in sorted(por_regla, key=lambda r: REGLAS.get(r, (1, "", 99))[2]):
        seccion, accion, _ = REGLAS.get(regla, (1, "Revisar manualmente", 99))
        filas.append({"regla": regla, "seccion": seccion, "accion": accion, "lineas": sorted(por_regla[regla])})
    return filas


# ---------------------------------------------------------------- pruebas de caracterización
def cargar_modulo(ruta: str, codigo: str) -> ModuleType:
    """Carga el módulo revisado para calcular los valores esperados (solo código del repositorio del curso)."""
    if es_del_repositorio(ruta):
        carpeta = str(herr.CARPETA_CODIGO)
        if carpeta not in sys.path:
            sys.path.insert(0, carpeta)
        return importlib.import_module(ruta.removesuffix(".py").replace("/", "."))
    nombre = "devassist_entrada_" + Path(ruta).stem
    spec = importlib.util.spec_from_loader(nombre, loader=None)
    modulo = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    exec(compile(codigo, ruta, "exec"), modulo.__dict__)  # noqa: S102 - entradas propias del equipo
    return modulo


def _nombre_prueba(indice: int, funcion: str, descripcion: str) -> str:
    sufijo = re.sub(r"[^a-z0-9]+", "_", descripcion.lower().translate(str.maketrans("áéíóúñü", "aeiounu"))).strip("_")
    return f"test_{indice:02d}_{funcion}_{'_'.join(sufijo.split('_')[:5])}"


def casos_de(ruta: str) -> list[dict[str, Any]]:
    catalogo = json.loads(CASOS.read_text(encoding="utf-8"))
    if ruta not in catalogo:
        raise KeyError(f"No hay casos de prueba para {ruta} en {CASOS.name}")
    return catalogo[ruta]


def caracterizar(ruta: str, codigo: str) -> list[CasoPrueba]:
    """Calcula el valor que devuelve HOY el código en cada caso (pruebas de caracterización)."""
    with contextlib.redirect_stdout(io.StringIO()):  # el código heredado usa print
        return _caracterizar(ruta, codigo)


def _caracterizar(ruta: str, codigo: str) -> list[CasoPrueba]:
    modulo = cargar_modulo(ruta, codigo)
    espacio = dict(vars(modulo))
    espacio["Decimal"] = Decimal
    casos = []
    for indice, caso in enumerate(casos_de(ruta), 1):
        llamada = f"{caso['funcion']}({caso['args']})"
        esperado, fuente = None, f"{F_EJECUCION} ejecución del código actual"
        lanza = caso.get("lanza")
        if not lanza:
            valor = eval(llamada, espacio)  # noqa: S307 - casos del catálogo del equipo
            if ruta == "tarifas/calculo.py" and caso["funcion"] == "calc":
                valor_herramienta = eval(f"calcular_tarifa({caso['args']})", {"calcular_tarifa": herr.calcular_tarifa})
                if valor_herramienta != valor:
                    raise ValueError(f"calcular_tarifa y el código no coinciden en {llamada}")
                fuente = f"{F_TARIFA} calcular_tarifa"
            esperado = repr(valor)
        casos.append(CasoPrueba(_nombre_prueba(indice, caso["funcion"], caso["descripcion"]), caso["funcion"], llamada,
                                caso["descripcion"], esperado, lanza, fuente))
    return casos


def codigo_pruebas(ruta: str, codigo: str, casos: list[CasoPrueba]) -> str:
    """Fichero pytest con una prueba por caso. Los módulos de ``documental/entradas`` se incrustan en la prueba
    porque ``ejecutar_pruebas`` solo copia el repositorio ``datos/atlantica/codigo``."""
    cabecera = ['"""Pruebas de caracterización generadas por el pipeline documental de DevAssist."""', "",
                "from decimal import Decimal", "", "import pytest", ""]
    if es_del_repositorio(ruta):
        cabecera.append(f"import {ruta.removesuffix('.py').replace('/', '.')} as modulo")
    else:
        cabecera += ["import importlib.util", "import pathlib", "",
                     f"FUENTE = {codigo!r}",
                     f"_RUTA = pathlib.Path(__file__).with_name({Path(ruta).name!r})",
                     '_RUTA.write_text(FUENTE, encoding="utf-8")',
                     f"_SPEC = importlib.util.spec_from_file_location({Path(ruta).stem!r}, _RUTA)",
                     "modulo = importlib.util.module_from_spec(_SPEC)",
                     "_SPEC.loader.exec_module(modulo)"]
    cuerpo = []
    for caso in casos:
        cuerpo += ["", "", f"def {caso.nombre}() -> None:", f'    """{caso.descripcion}."""']
        llamada = re.sub(r"\b([A-Z_]{3,})\b", r"modulo.\1", caso.llamada)  # constantes del módulo (IVA_REDUCIDO)
        if caso.lanza:
            cuerpo += [f"    with pytest.raises({caso.lanza}):", f"        modulo.{llamada}"]
        else:
            comparacion = "is None" if caso.esperado == "None" else f"== {caso.esperado}"  # §1: E711
            cuerpo.append(f"    assert modulo.{llamada} {comparacion}")
    return "\n".join(cabecera + cuerpo) + "\n"


# ---------------------------------------------------------------- todo junto
def analizar(ruta: str) -> DatosRevision:
    """Reúne todos los datos del informe. Cada dato queda asociado a su fuente (F1 a F7)."""
    codigo = leer_entrada(ruta)
    texto_guia = GUIA.read_text(encoding="utf-8")
    hallazgos = incumplimientos(codigo)
    secciones = secciones_guia(texto_guia)
    por_seccion = {n: sum(1 for h in hallazgos if h.seccion == n) for n in secciones}
    casos = caracterizar(ruta, codigo)
    pruebas = codigo_pruebas(ruta, codigo, casos)
    resultado = herr.ejecutar_pruebas(pruebas)
    funciones = [n.name for n in ast.walk(ast.parse(codigo)) if isinstance(n, ast.FunctionDef)]
    fuentes = {
        F_FICHERO: f"`{ruta}` (huella {huella(codigo)})",
        F_GUIA: f"`{NOMBRE_GUIA}` ({version_guia(texto_guia)})",
        F_ESTILO: "herramienta `comprobar_estilo` (equipos/e1_devassist/herramientas.py)",
        F_NOMBRES: "comprobación propia `comprobar_nombres` (documental/analisis.py, §2 de la guía)",
        F_PRUEBAS: "herramienta `ejecutar_pruebas` (copia aislada del repositorio)",
        F_EJECUCION: "ejecución del código actual (pruebas de caracterización)",
    }
    if any(c.fuente.startswith(F_TARIFA) for c in casos):
        fuentes[F_TARIFA] = "herramienta `calcular_tarifa`"
    return DatosRevision(
        ruta=ruta, huella_fichero=huella(codigo), lineas_codigo=len(codigo.splitlines()), funciones=funciones,
        incumplimientos=hallazgos, por_seccion=por_seccion, secciones_guia=secciones,
        version_guia=version_guia(texto_guia), pruebas=casos, codigo_pruebas=pruebas, resultado_pruebas=resultado,
        cambios=cambios_propuestos(hallazgos), fuentes=dict(sorted(fuentes.items())),
    )
