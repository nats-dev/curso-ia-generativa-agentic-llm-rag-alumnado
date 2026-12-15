"""Sesión 6 - Ejercicio 2: búsqueda léxica (BM25), semántica e híbrida (RRF).

    python sesion_06_embeddings_busqueda/ejercicios/s06_ej2_busqueda.py
"""

from __future__ import annotations

import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
from rank_bm25 import BM25Okapi

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from comun import llm  # noqa: E402
from comun.documentos import Trozo, cargar_trozos  # noqa: E402

# Artículos, preposiciones, conjunciones y palabras de pregunta que no ayudan a distinguir documentos.
# Van ya sin tildes porque se comparan después de normalizar.
PALABRAS_VACIAS = frozenset(
    "el la los las un una unos unas lo al del "
    "a ante bajo con contra de desde en entre hacia hasta para por segun sin sobre tras "
    "y e o u ni que pero mas si no ya tambien "
    "me te se le les mi mis tu tus su sus nos "
    "es son esta estan este esto ese esa hay ser "
    "como cual cuales cuando cuanto cuanta cuantos cuantas donde quien "
    "muy algo puedo tengo uno".split()
)

# Un término es una secuencia de letras/dígitos que puede llevar dentro puntos o guiones
# (t3.medium, FARO-142), pero nunca al principio ni al final.
_TERMINO = re.compile(r"[\w]+(?:[.\-][\w]+)*")


def _quitar_tildes(texto: str) -> str:
    """Quita los diacríticos carácter a carácter salvo en la ñ, que es otra letra."""
    salida = []
    for c in texto:
        if c == "ñ":
            salida.append(c)
            continue
        base = unicodedata.normalize("NFD", c)
        salida.append("".join(x for x in base if not unicodedata.combining(x)))
    return "".join(salida)


def tokenizar(texto: str) -> list[str]:
    """Pasa a minúsculas, quita tildes (no la ñ), extrae los términos y descarta los de una
    letra y las palabras vacías. Se usa igual para documentos y consultas.

    ``"¿Qué tipos de instancia, t3.medium o m6i.large?"`` → ``["tipos", "instancia", "t3.medium", "m6i.large"]``
    """
    limpio = _quitar_tildes(texto.lower())
    return [t for t in _TERMINO.findall(limpio) if len(t) > 1 and t not in PALABRAS_VACIAS]


def _mejores(trozos: list[Trozo], puntuaciones, k: int) -> list[tuple[Trozo, float]]:
    """Los ``k`` trozos con más puntuación; a igualdad, el que va antes en la lista."""
    ranking = sorted(enumerate(puntuaciones), key=lambda par: (-par[1], par[0]))
    return [(trozos[i], float(p)) for i, p in ranking[:k]]


class BuscadorBM25:
    def __init__(self, trozos: list[Trozo]) -> None:
        self.trozos = trozos
        corpus = [tokenizar(trozo.texto) for trozo in trozos]
        self.bm25 = BM25Okapi(corpus)

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Trozo, float]]:
        terminos = tokenizar(consulta)
        return _mejores(self.trozos, self.bm25.get_scores(terminos), k)


class BuscadorSemantico:
    def __init__(self, trozos: list[Trozo]) -> None:
        self.trozos = trozos
        vectores = np.asarray(llm.embeddings([trozo.texto for trozo in trozos]), dtype=float)
        self.vectores = self._unitarios(vectores)

    @staticmethod
    def _unitarios(m: np.ndarray) -> np.ndarray:
        normas = np.linalg.norm(m, axis=-1, keepdims=True)
        return m / np.where(normas == 0, 1.0, normas)

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Trozo, float]]:
        q = self._unitarios(np.asarray(llm.embeddings(consulta), dtype=float))[0]
        return _mejores(self.trozos, self.vectores @ q, k)


def fusion_rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal Rank Fusion: cada id suma 1 / (k + posición) en cada lista donde aparece
    (la primera posición es 1). Se devuelve de mayor a menor; los empates mantienen el orden
    en que cada id apareció por primera vez.
    """
    puntos: defaultdict[str, float] = defaultdict(float)
    for ranking in rankings:
        for posicion, ident in enumerate(ranking, start=1):
            puntos[ident] += 1 / (k + posicion)
    # El diccionario conserva el orden de inserción y sorted es estable, así que los empates
    # quedan en orden de primera aparición sin tener que guardarlo aparte.
    return sorted(puntos.items(), key=lambda par: -par[1])


class BuscadorHibrido:
    def __init__(self, lexico: BuscadorBM25, semantico: BuscadorSemantico, candidatos: int = 20) -> None:
        self.buscadores = (lexico, semantico)
        self.candidatos = candidatos
        self.trozo_de = {trozo.id: trozo for trozo in lexico.trozos}

    def buscar(self, consulta: str, k: int = 5) -> list[tuple[Trozo, float]]:
        listas = [[trozo.id for trozo, _ in b.buscar(consulta, self.candidatos)] for b in self.buscadores]
        return [(self.trozo_de[ident], puntos) for ident, puntos in fusion_rrf(listas)[:k]]


if __name__ == "__main__":
    trozos = cargar_trozos()
    lexico = BuscadorBM25(trozos)
    semantico = BuscadorSemantico(trozos)
    buscadores = {"BM25": lexico, "Semántico": semantico, "Híbrido": BuscadorHibrido(lexico, semantico)}
    consultas = [
        "¿Cuándo se reúne el CAB?",
        "ATL-INF-006 etiquetas",
        "¿Con cuánto tiempo pido los días libres?",
    ]
    for consulta in consultas:
        print(f"\n### {consulta}")
        for nombre, buscador in buscadores.items():
            primeros = buscador.buscar(consulta, 2)
            print(f"  {nombre:<10} " + " | ".join(f"{t.referencia[:50]} ({p:.3f})" for t, p in primeros))
