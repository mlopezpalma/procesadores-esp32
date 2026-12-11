"""Figura 69-curva: curva de aprendizaje del autocodificador de
vibraciones: error cuadrático medio de reconstrucción por época.
"""
import importlib

import tiempos  # noqa: F401

importlib.import_module("68_curva").dibujar("vibraciones.json", "69-curva.png", con_acierto=False)
