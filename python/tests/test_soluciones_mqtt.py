"""Pruebas de las soluciones en Python de los capítulos 42 a 44."""
from __future__ import annotations

import importlib.util
from pathlib import Path

SOL = Path(__file__).resolve().parent.parent.parent / "soluciones"


def cargar(ruta: str):
    spec = importlib.util.spec_from_file_location("sol", SOL / ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_contador_de_perdidos_y_repetidos():
    c = cargar("42-e14-perdidas/perdidas.py").Contador()
    for n in (1, 2, 3, 3, 6, 7, 1, 2):       # dup, hueco y reinicio
        c.anotar("libro/x/temperatura", n)
    t = "libro/x/temperatura"
    assert c.perdidos[t] == 2 and c.repetidos[t] == 1
    assert c.reinicios[t] == 1 and c.ultimo[t] == 2


def test_protocolo_de_linea_de_influx():
    import sys
    sys.path.insert(0, str(SOL.parent / "python"))
    from mqtt.a_influx import linea
    ln = linea("libro/a1b2c3/temperatura",
               b'{"temp":23.4,"n":7,"ok":true}', 10)
    assert ln == ("temperatura,placa=a1b2c3 n=7i,ok=true,temp=23.4 10")
    assert linea("otra/cosa", b"{}", 1) is None
    assert linea("libro/x/rele", b"ON", 1) is None
