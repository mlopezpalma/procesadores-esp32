"""Figura 69-confusion: matriz de confusión de la red de gestos int8 con
los datos de prueba sintéticos (python/tinyml/modelos/gestos.json).
"""
import importlib

import tiempos  # noqa: F401

importlib.import_module("68_confusion").dibujar("gestos.json", "69-confusion.png", 3.0)
