"""Sesión 6 - Ejercicio 1: medidas de similitud."""

from __future__ import annotations

import numpy as np


def normalizar(v) -> np.ndarray:
    """Vector dividido por su norma. Un vector de norma 0 se devuelve sin cambios (como array de float)."""
    vector = np.asarray(v, dtype=float)
    norma = np.linalg.norm(vector)
    return vector / norma if norma else vector.copy()


def coseno(a, b) -> float:
    """Similitud coseno. 0.0 si alguno de los vectores tiene norma 0."""
    va, vb = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    na, nb = np.linalg.norm(va), np.linalg.norm(vb)
    if na == 0 or nb == 0:
        return 0.0
    return float(normalizar(va) @ normalizar(vb))


def distancia_euclidea(a, b) -> float:
    """Distancia euclídea entre dos vectores."""
    va, vb = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return float(np.linalg.norm(va - vb))


def matriz_similitud(vectores) -> np.ndarray:
    """Matriz n × n de similitudes coseno, calculada con una multiplicación de matrices (sin bucles)."""
    matriz = np.asarray(vectores, dtype=float)
    if matriz.size == 0:
        return np.empty((0, 0), dtype=float)
    normas = np.linalg.norm(matriz, axis=1, keepdims=True)
    matriz_normalizada = np.divide(
        matriz,
        normas,
        out=np.zeros_like(matriz, dtype=float),
        where=normas != 0,
    )
    return matriz_normalizada @ matriz_normalizada.T


def mas_similares(consulta, vectores, k: int = 3) -> list[tuple[int, float]]:
    """Índices de los ``k`` vectores más similares a la consulta con su similitud coseno,
    de mayor a menor. A igual similitud, el índice menor primero."""
    similitudes = matriz_similitud([consulta, *vectores])[0, 1:]
    indices = sorted(range(len(vectores)), key=lambda i: (-similitudes[i], i))[:k]
    return [(i, float(similitudes[i])) for i in indices]
