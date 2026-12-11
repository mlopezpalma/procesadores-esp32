"""Pruebas de la biblioteca exploracion_libro (capítulos 7 y 8).

1. Cada filtro de exploracion_libro.h, compilado con g++ en el PC, da
   lectura a lectura lo mismo que su modelo de repo/calculos/cap07.py,
   del que salen las cifras del capítulo.
2. Las cifras clave del texto: retardos, picos rechazados y una sola
   transición ante el rebote.
3. El temporizador a la conexión y la histéresis se comportan como
   dice el texto.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import importlib.util
import random
import shutil
import subprocess
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parent.parent
LIB = REPO / "lib" / "exploracion_libro" / "src"
_spec = importlib.util.spec_from_file_location("cap07", REPO / "calculos" / "cap07.py")
cap07 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cap07)


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    if not shutil.which("g++"):
        pytest.skip("sin g++")
    exe = tmp_path_factory.mktemp("arnes") / "arnes_exploracion"
    subprocess.run(["g++", "-std=c++17", "-O2", "-I", str(LIB), "-o", str(exe),
                    str(AQUI / "arnes_exploracion.cpp")], check=True)

    def correr(filtro, xs):
        r = subprocess.run([str(exe)], input=f"{filtro} " + " ".join(map(str, xs)) + "\n",
                           capture_output=True, text=True, check=True)
        return [int(v) for v in r.stdout.split()]
    return correr


def secuencias(analogica):
    rnd = random.Random(7)
    fijas = [[1] * 20, [1] + [0] * 20, cap07.REBOTE + [1] * 15, [0, 1] * 10]
    if analogica:
        fijas = [[4095 * v for v in s] for s in fijas]
        return fijas + [[rnd.randrange(4096) for _ in range(200)] for _ in range(5)]
    return fijas + [[rnd.randrange(2) for _ in range(200)] for _ in range(5)]


@pytest.mark.parametrize("nombre,modelo", [("ig", cap07.iguales), ("may", cap07.mayoria),
                                           ("int", cap07.integrador)])
def test_filtros_digitales_igual_que_el_modelo(arnes, nombre, modelo):
    for xs in secuencias(False):
        assert arnes(nombre, xs) == modelo(xs)


@pytest.mark.parametrize("nombre,modelo", [("mm", cap07.media_movil), ("ex", cap07.exponencial)])
def test_filtros_analogicos_igual_que_el_modelo(arnes, nombre, modelo):
    for xs in secuencias(True):
        assert arnes(nombre, xs) == modelo(xs)


def test_rebote_una_sola_transicion():
    xs = cap07.REBOTE + [1] * 20
    for fn in (cap07.iguales, cap07.mayoria, cap07.integrador):
        assert cap07.transiciones(fn(xs)) == 1
    assert cap07.transiciones(xs) > 1


def test_picos_rechazados():
    assert cap07.pico_max_rechazado(cap07.iguales) == cap07.N_IGUALES - 1
    assert cap07.pico_max_rechazado(cap07.mayoria) == cap07.W_MAYORIA // 2
    assert cap07.pico_max_rechazado(cap07.integrador) == cap07.I_ALTO - 1


def test_ton_e_histeresis(arnes):
    assert arnes("ton", [1, 1, 1, 1, 1, 0, 1]) == [0, 0, 0, 1, 1, 0, 0]
    assert arnes("his", [2000, 2867, 2600, 2458, 2457, 2600]) == [0, 1, 1, 1, 0, 0]
