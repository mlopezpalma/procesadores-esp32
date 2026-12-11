"""De una frase en español a una orden de la lámpara.

El reconocedor devuelve texto libre («¿Puedes encender la luz, por
favor?»). Aquí se normaliza (minúsculas, sin tildes ni signos) y se
busca un verbo conocido y un objeto conocido. Lo que no encaja se
rechaza: una orden dudosa no se ejecuta. Devuelve
    {"orden": "luz", "valor": 0…100}  o  None.
"""
from __future__ import annotations

import re
import unicodedata

ENCENDER = ("enciende", "encender", "enciendes", "prende", "prender",
            "activa", "activar", "pon", "dar", "da")
APAGAR = ("apaga", "apagar", "apagas", "desactiva", "desactivar",
          "quita", "quitar")
SUBIR = ("sube", "subir", "aumenta", "aumentar", "mas")
BAJAR = ("baja", "bajar", "reduce", "reducir", "atenua", "menos")
OBJETOS = ("luz", "luces", "lampara", "flexo")
NUMEROS = {"cero": 0, "diez": 10, "veinte": 20, "treinta": 30,
           "cuarenta": 40, "cincuenta": 50, "sesenta": 60,
           "setenta": 70, "ochenta": 80, "noventa": 90, "cien": 100}
PASO = 25          # lo que suben o bajan «sube» y «baja»


def normalizar(texto: str) -> list[str]:
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z]+|\d+", t)


def interpretar(texto: str, actual: int = 0) -> dict | None:
    """Orden de la frase, o None si no hay una clara. «actual» es el
    brillo de ahora, para «sube» y «baja»."""
    p = normalizar(texto)
    if not any(o in p for o in OBJETOS):
        return None
    for i, w in enumerate(p):
        if w == "no" and i + 1 < len(p):   # «no enciendas la luz»
            return None
    numero = None
    for i, w in enumerate(p):
        v = int(w) if w.isdigit() else NUMEROS.get(w)
        if v is not None and i + 1 < len(p) and p[i + 1] in (
                "por", "porciento", "%"):
            numero = v
    if numero is not None and not 0 <= numero <= 100:
        return None
    if any(w in APAGAR for w in p):
        return {"orden": "luz", "valor": 0}
    if numero is not None and any(w in ENCENDER + SUBIR + BAJAR
                                  for w in p):
        return {"orden": "luz", "valor": numero}
    if any(w in SUBIR for w in p):
        return {"orden": "luz", "valor": min(100, actual + PASO)}
    if any(w in BAJAR for w in p):
        return {"orden": "luz", "valor": max(0, actual - PASO)}
    if any(w in ENCENDER for w in p):
        return {"orden": "luz", "valor": 100}
    return None
