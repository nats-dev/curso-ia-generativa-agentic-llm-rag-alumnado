"""Sesión 6 - Ejercicio 1: medidas de similitud entre vectores."""

from __future__ import annotations

import numpy as np


def _como_array(v) -> np.ndarray:
    return np.asarray(v, dtype=float)


def normalizar(v) -> np.ndarray:
    """Devuelve ``v`` con norma 1. Si la norma es 0 no se puede dividir: se devuelve el vector tal cual."""
    v = _como_array(v)
    norma = np.sqrt(np.sum(v * v))
    if norma == 0:
        return v
    return v / norma


def coseno(a, b) -> float:
    """cos(a, b) = a·b / (|a|·|b|). Si algún vector es nulo la similitud es 0."""
    a, b = _como_array(a), _como_array(b)
    denominador = np.linalg.norm(a) * np.linalg.norm(b)
    if denominador == 0:
        return 0.0
    return float(np.dot(a, b) / denominador)


def distancia_euclidea(a, b) -> float:
    """sqrt(sum((a_i - b_i)^2))."""
    diferencia = _como_array(a) - _como_array(b)
    return float(np.sqrt(np.dot(diferencia, diferencia)))


def matriz_similitud(vectores) -> np.ndarray:
    """Similitud coseno de todos contra todos sin bucles.

    Primero la matriz de productos escalares (Gram, ``X @ X.T``) y luego se divide cada
    celda (i, j) por |x_i|·|x_j|, que es el producto exterior del vector de normas.
    Los vectores nulos dan similitud 0 con todos.
    """
    x = _como_array(vectores)
    gram = x @ x.T
    normas = np.sqrt(np.diag(gram))
    denominadores = np.outer(normas, normas)
    return np.divide(gram, denominadores, out=np.zeros_like(gram), where=denominadores != 0)


def mas_similares(consulta, vectores, k: int = 3) -> list[tuple[int, float]]:
    """Los ``k`` vectores más parecidos a ``consulta`` como ``(índice, similitud)``,
    de más a menos similar; si empatan, primero el índice más bajo."""
    x = _como_array(vectores)
    q = _como_array(consulta)
    denominadores = np.linalg.norm(x, axis=1) * np.linalg.norm(q)
    productos = x @ q
    similitudes = np.divide(productos, denominadores, out=np.zeros_like(productos), where=denominadores != 0)
    # lexsort ordena por la última clave primero: similitud descendente y, a igualdad, índice ascendente
    orden = np.lexsort((np.arange(len(similitudes)), -similitudes))
    return [(int(i), float(similitudes[i])) for i in orden[:k]]
