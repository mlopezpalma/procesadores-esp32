"""Espejo en Python de retencion.h (proyecto 76a): qué carpetas
/eventos/AAAAMMDD han caducado. Lo usa también la aplicación de
escritorio para borrar las fotos que guarda en el PC."""
from __future__ import annotations

import re


def _div(a: int, b: int) -> int:
    """División entera que trunca hacia cero, como en C++."""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b > 0) else -q


def dias_desde_civil(a: int, m: int, d: int) -> int:
    """Algoritmo days_from_civil de H. Hinnant, paso a paso igual que
    en la placa (también para fechas imposibles como el 31 de abril,
    que da el 1 de mayo)."""
    a -= m <= 2
    era = _div(a if a >= 0 else a - 399, 400)
    ade = a - era * 400
    dda = _div(153 * (m + (-3 if m > 2 else 9)) + 2, 5) + d - 1
    dde = ade * 365 + _div(ade, 4) - _div(ade, 100) + dda
    return era * 146097 + dde - 719468


def dias_de_carpeta(nombre: str) -> int:
    """«20261203» → días desde 1970; −1 si no es una fecha."""
    if not re.fullmatch(r"[0-9]{8}", nombre):
        return -1
    a, m, d = int(nombre[:4]), int(nombre[4:6]), int(nombre[6:])
    if not (1 <= m <= 12 and 1 <= d <= 31):
        return -1
    return dias_desde_civil(a, m, d)


def caducada(nombre: str, hoy: int, dias_max: int) -> bool:
    dia = dias_de_carpeta(nombre)
    return dia >= 0 and hoy - dia > dias_max
