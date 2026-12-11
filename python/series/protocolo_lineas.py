"""Protocolo de líneas de InfluxDB: codificar y analizar.

    medida,etiqueta=valor,… campo=valor,… marca_de_tiempo

Reglas de escapado (documentación de InfluxDB v2, «Line protocol»):
  - medida: coma y espacio;
  - claves y valores de etiqueta y claves de campo: coma, igual y
    espacio;
  - campos de texto: entre comillas, con \\ delante de " y de \\.
Tipos: real (por defecto), entero con «i», sin signo con «u»,
booleano (true/false) y texto. Las etiquetas no pueden estar vacías
y los nombres no pueden empezar por «_». No se admiten saltos de
línea dentro de los valores.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

_ESC_MEDIDA = re.compile(r"([, ])")
_ESC_CLAVE = re.compile(r"([,= ])")
_ESC_TEXTO = re.compile(r'(["\\])')


class Entero(int):
    """Entero sin signo: se escribe con «u» (InfluxDB lo guarda como
    uint64). Un int normal se escribe con «i»."""


def _sin_saltos(t: str) -> str:
    if "\n" in t or "\r" in t:
        raise ValueError(f"salto de línea en {t!r}")
    return t


def _nombre(t: str, patron: re.Pattern) -> str:
    if not t:
        raise ValueError("nombre vacío")
    if t.startswith("_"):
        raise ValueError(f"{t!r}: los nombres con _ son de InfluxDB")
    return patron.sub(r"\\\1", _sin_saltos(t))


def valor_campo(v) -> str:
    if isinstance(v, bool):                 # antes que int: bool es int
        return "true" if v else "false"
    if isinstance(v, Entero):
        if v < 0:
            raise ValueError("un «u» no puede ser negativo")
        return f"{int(v)}u"
    if isinstance(v, int):
        return f"{v}i"
    if isinstance(v, float):
        if not math.isfinite(v):
            raise ValueError("InfluxDB no guarda NaN ni infinitos")
        return repr(v)                      # el más corto que es exacto
    if isinstance(v, str):
        return '"' + _ESC_TEXTO.sub(r"\\\1", _sin_saltos(v)) + '"'
    raise TypeError(f"tipo de campo no admitido: {type(v).__name__}")


def linea(medida: str, etiquetas: dict[str, str] | None,
          campos: dict, marca: int | None = None) -> str:
    """Una línea. Las etiquetas se ordenan por clave, como recomienda
    InfluxDB (le ahorra ordenarlas al guardar)."""
    if not campos:
        raise ValueError("una línea necesita al menos un campo")
    partes = [_nombre(medida, _ESC_MEDIDA)]
    for k in sorted(etiquetas or {}):
        v = str(etiquetas[k])
        if v == "":
            raise ValueError(f"etiqueta {k!r} vacía")
        v = _ESC_CLAVE.sub(r"\\\1", _sin_saltos(v))
        partes.append(f"{_nombre(k, _ESC_CLAVE)}={v}")
    cab = ",".join(partes)
    cuerpo = ",".join(f"{_nombre(k, _ESC_CLAVE)}={valor_campo(v)}"
                      for k, v in campos.items())
    return f"{cab} {cuerpo}" + (f" {int(marca)}" if marca is not None
                                else "")


@dataclass
class Punto:
    medida: str
    etiquetas: dict = field(default_factory=dict)
    campos: dict = field(default_factory=dict)
    marca: int | None = None


def _partir(texto: str, separadores: str) -> list[str]:
    """Parte por los separadores que no van escapados ni entre
    comillas. Devuelve los trozos todavía escapados."""
    trozos, actual, comillas, i = [], [], False, 0
    while i < len(texto):
        c = texto[i]
        if c == "\\" and i + 1 < len(texto):
            actual += [c, texto[i + 1]]
            i += 2
            continue
        if c == '"':
            comillas = not comillas
        if c in separadores and not comillas:
            trozos.append("".join(actual))
            actual = []
        else:
            actual.append(c)
        i += 1
    if comillas:
        raise ValueError("comillas sin cerrar")
    trozos.append("".join(actual))
    return trozos


def _quitar_escapes(t: str) -> str:
    return re.sub(r"\\(.)", r"\1", t)


def _leer_valor(t: str):
    if t.startswith('"'):
        if len(t) < 2 or not t.endswith('"'):
            raise ValueError(f"texto mal cerrado: {t}")
        return _quitar_escapes(t[1:-1])
    if t in ("t", "T", "true", "True", "TRUE"):
        return True
    if t in ("f", "F", "false", "False", "FALSE"):
        return False
    if re.fullmatch(r"-?\d+i", t):
        return int(t[:-1])
    if re.fullmatch(r"\d+u", t):
        return Entero(t[:-1])
    return float(t)                     # ValueError si no es número


def analizar(texto: str) -> Punto:
    """Una línea → Punto. Lanza ValueError si está mal formada, como
    haría InfluxDB con un 400."""
    texto = texto.rstrip("\r")
    secciones = _partir(texto, " ")
    if len(secciones) not in (2, 3) or "" in secciones:
        raise ValueError(f"se esperan 2 o 3 secciones: {texto!r}")
    cab = _partir(secciones[0], ",")
    p = Punto(_quitar_escapes(cab[0]))
    for et in cab[1:]:
        k, _, v = _partir_igual(et)
        if not v:
            raise ValueError(f"etiqueta sin valor: {et!r}")
        p.etiquetas[_quitar_escapes(k)] = _quitar_escapes(v)
    for cm in _partir(secciones[1], ","):
        k, _, v = _partir_igual(cm)
        if not k or not v:
            raise ValueError(f"campo mal formado: {cm!r}")
        p.campos[_quitar_escapes(k)] = _leer_valor(v)
    if len(secciones) == 3:
        if not re.fullmatch(r"-?\d+", secciones[2]):
            raise ValueError(f"marca no válida: {secciones[2]}")
        p.marca = int(secciones[2])
    return p


def _partir_igual(t: str) -> tuple[str, str, str]:
    """clave=valor con el primer «=» no escapado."""
    i = 0
    while i < len(t):
        if t[i] == "\\":
            i += 2
            continue
        if t[i] == "=":
            return t[:i], "=", t[i + 1:]
        i += 1
    return t, "", ""


def analizar_lote(cuerpo: str) -> list[Punto]:
    """Varias líneas; las vacías y los comentarios (#) se saltan."""
    puntos = []
    for n, ln in enumerate(cuerpo.split("\n"), 1):
        if ln.strip() == "" or ln.startswith("#"):
            continue
        try:
            puntos.append(analizar(ln))
        except ValueError as e:
            raise ValueError(f"línea {n}: {e}") from None
    return puntos
