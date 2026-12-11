"""Escenarios de uso del capítulo 71 (los usan cap71.py y la figura
70_coste.py). Los tokens de texto son HIPÓTESIS, no medidas: cámbialos
aquí y se recalcula todo.

nombre: (tokens de entrada, tokens de salida, peticiones al día)
"""
import math

HERR_DEF = 300   # tokens de las tres definiciones de herramientas
SISTEMA_HERR = 286   # tokens que añade la API (página de precios)


def tokens_imagen(w, h, largo_max=2576, tok_max=4784):
    """⌈w/28⌉·⌈h/28⌉, tras reducir la imagen a los límites del
    modelo (platform.claude.com/docs/en/build-with-claude/vision)."""
    esc = min(1.0, largo_max / max(w, h))
    w, h = w * esc, h * esc
    n = math.ceil(w / 28) * math.ceil(h / 28)
    if n > tok_max:
        f = math.sqrt(tok_max / n)
        w, h = w * f, h * f
        n = math.ceil(w / 28) * math.ceil(h / 28)
    return n


ESCENARIOS = {
    "pulsador": (60, 120, 20),
    "camara": (60 + tokens_imagen(640, 480), 80, 144),
    "voz": (80, 100, 30),
    "orden": (2 * (SISTEMA_HERR + HERR_DEF + 40) + 60, 60 + 40, 20),
}
NOMBRES = {"pulsador": "Pulsador (71c)", "camara": "Cámara (71d)",
           "voz": "Voz (71e)", "orden": "Órdenes (71f)"}
