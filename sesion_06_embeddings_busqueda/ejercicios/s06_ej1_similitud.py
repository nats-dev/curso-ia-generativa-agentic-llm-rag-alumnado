"""Sesión 6 - Ejercicio 1: medidas de similitud."""

from __future__ import annotations

import numpy as np


def normalizar(v) -> np.ndarray:
    """Vector dividido por su norma. Un vector de norma 0 se devuelve sin cambios (como array de float)."""
    vector = np.asarray(v, dtype=float)
    norma = np.linalg.norm(vector)
    if norma == 0:
        return vector
    return vector / norma


def coseno(a, b) -> float:
    """Similitud coseno. 0.0 si alguno de los vectores tiene norma 0."""
    vector_a = np.asarray(a, dtype=float)
    vector_b = np.asarray(b, dtype=float)
    norma_a = np.linalg.norm(vector_a)
    norma_b = np.linalg.norm(vector_b)
    if norma_a == 0 or norma_b == 0:
        return 0.0
    return float(np.dot(vector_a, vector_b) / (norma_a * norma_b))


def distancia_euclidea(a, b) -> float:
    """Distancia euclídea entre dos vectores."""
    return float(np.linalg.norm(np.asarray(a, dtype=float) - np.asarray(b, dtype=float)))


def matriz_similitud(vectores) -> np.ndarray:
    """Matriz n × n de similitudes coseno, calculada con una multiplicación de matrices (sin bucles)."""
    matriz = np.asarray(vectores, dtype=float)
    if matriz.size == 0:
        return np.empty((0, 0), dtype=float)
    if matriz.ndim == 1:
        matriz = matriz.reshape(1, -1)
    normas = np.linalg.norm(matriz, axis=1, keepdims=True)
    normalizados = np.divide(matriz, normas, out=np.zeros_like(matriz), where=normas != 0)
    return normalizados @ normalizados.T


def mas_similares(consulta, vectores, k: int = 3) -> list[tuple[int, float]]:
    """Índices de los ``k`` vectores más similares a la consulta con su similitud coseno,
    de mayor a menor. A igual similitud, el índice menor primero."""
    matriz = np.asarray(vectores, dtype=float)
    if k <= 0 or matriz.size == 0:
        return []
    if matriz.ndim == 1:
        matriz = matriz.reshape(1, -1)

    consulta = np.asarray(consulta, dtype=float)
    norma_consulta = np.linalg.norm(consulta)
    if norma_consulta == 0:
        puntuaciones = np.zeros(matriz.shape[0], dtype=float)
    else:
        normas = np.linalg.norm(matriz, axis=1, keepdims=True)
        normalizados = np.divide(matriz, normas, out=np.zeros_like(matriz), where=normas != 0)
        puntuaciones = normalizados @ (consulta / norma_consulta)

    indices = np.argsort(-puntuaciones, kind="stable")[:k]
    return [(int(i), float(puntuaciones[i])) for i in indices]
