"""Pruebas del paquete radar (capítulo 22).

1. Las tramas de ejemplo de las hojas de datos de Hi-Link (LD2410
   protocolo V1.02, p. 19; LD2450 protocolo V1.02, p. 17) se
   decodifican con los valores que da el documento.
2. Las órdenes construidas coinciden byte a byte con las del documento.
3. El lector se resincroniza con basura, tramas partidas y bytes
   perdidos.
4. El decodificador C++ del proyecto 22d/22e, compilado con g++,
   da lo mismo que el de Python.
5. La simulación FMCW encuentra las distancias, respeta la resolución
   c/2B y mide la velocidad por la fase entre rampas.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from radar import fmcw, ld2410, ld2450  # noqa: E402

PROY = AQUI.parent.parent / "proyectos"
H = bytes.fromhex
BASICA = H("F4F3F2F1 0D00 02AA0251000000003B0000 5500 F8F7F6F5"
           .replace(" ", ""))
INGEN = H(("F4F3F2F1 2300 01AA031E003C0000390000 0808"
           " 3C2205030304030605 000039101306060804 0305 5500 F8F7F6F5")
          .replace(" ", ""))
T2450 = H("AAFF0300 0E03B18610004001" + "00" * 16 + "55CC")


def test_ld2410_basica_del_documento():
    r = ld2410.Lector().meter(BASICA)
    assert len(r) == 1 and r[0]["tipo"] == "básico"
    assert r[0]["estado"] == 2
    assert r[0]["dist_mov_cm"] == 81
    assert r[0]["energia_rep"] == 59


def test_ld2410_ingenieria_del_documento():
    r = ld2410.Lector().meter(INGEN)[0]
    assert r["estado"] == 3 and r["dist_mov_cm"] == 30
    assert r["energia_mov"] == 60 and r["energia_rep"] == 57
    assert r["energias_mov"] == [60, 34, 5, 3, 3, 4, 3, 6, 5]
    assert r["energias_rep"] == [0, 0, 57, 16, 19, 6, 6, 8, 4]


def test_ld2410_ordenes_como_en_el_documento():
    assert ld2410.HABILITAR == H("FDFCFBFA0400FF00010004030201")
    assert ld2410.TERMINAR == H("FDFCFBFA0200FE0004030201")
    assert ld2410.INGENIERIA == H("FDFCFBFA0200620004030201")
    ack = H("FDFCFBFA0800FF01000001004000" + "04030201")
    r = ld2410.Lector().meter(ack)[0]
    assert r["orden"] == 0x00FF and r["ok"]


def test_ld2410_resincroniza():
    lec = ld2410.Lector()
    flujo = b"\x00\x13\xF4\xF3" + BASICA + BASICA[:-1] + INGEN
    salida = []
    for i in range(0, len(flujo), 5):          # llega a trozos
        salida += lec.meter(flujo[i:i + 5])
    # la segunda básica pierde su último byte: se descarta
    assert [s["tipo"] for s in salida] == ["básico", "ingeniería"]


def test_ld2450_ejemplo_del_documento():
    r = ld2450.Lector().meter(T2450)
    assert r == [[{"x_mm": -782, "y_mm": 1713, "v_cms": -16,
                   "res_mm": 320, "dist_mm": 1883, "angulo": -24.5}]]


def test_ld2450_signo_y_magnitud():
    assert ld2450.con_signo(0x8000 | 1713) == 1713
    assert ld2450.con_signo(782) == -782
    assert ld2450.con_signo(0x8000) == 0


def test_ld2450_resincroniza():
    flujo = b"\xAA\xFF" + T2450 + b"\x55" + T2450
    assert len(ld2450.Lector().meter(flujo)) == 2


def compilar(tmp_path, fuente, inc):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path / "arnes"
    subprocess.run([gpp, "-std=c++17", "-I", str(inc), str(fuente),
                    "-o", str(exe)], check=True)
    return exe


def test_cpp_ld2410_igual_que_python(tmp_path):
    exe = compilar(tmp_path, AQUI / "arnes_ld2410.cpp",
                   PROY / "22d-ld2410-uart" / "include")
    r = subprocess.run([str(exe)], input=(b"\x00" + BASICA + INGEN),
                       capture_output=True, check=True)
    lineas = r.stdout.decode().split()
    assert lineas[0] == "2,81,0,0,59,0"
    assert lineas[1] == ("3,30,60,0,57,0;60,34,5,3,3,4,3,6,5;"
                         "0,0,57,16,19,6,6,8,4")


def test_cpp_ld2450_igual_que_python(tmp_path):
    exe = compilar(tmp_path, AQUI / "arnes_ld2450.cpp",
                   PROY / "22e-ld2450-uart" / "include")
    r = subprocess.run([str(exe)], input=b"\x01\x02" + T2450,
                       capture_output=True, check=True)
    assert r.stdout.decode().split() == ["-782,1713,-16,320"]


def test_fmcw_distancias_y_resolucion():
    p = fmcw.Parametros()
    assert p.resolucion == pytest.approx(0.5996, abs=1e-3)
    d, a = fmcw.perfil(fmcw.senal_if([(1.5, 0, 1), (4.2, 0, 1)], p), p)
    picos = fmcw.picos(d, a)
    assert len(picos) == 2
    assert picos[0] == pytest.approx(1.5, abs=0.1)
    assert picos[1] == pytest.approx(4.2, abs=0.1)
    # dos blancos a 0,3 m (menos que c/2B) se funden en un pico
    d, a = fmcw.perfil(fmcw.senal_if([(2.0, 0, 1), (2.3, 0, 1)], p), p)
    assert len(fmcw.picos(d, a, 0.5)) == 1
    # a 1,8 m (tres veces c/2B; la ventana de Hann ensancha el
    # pico) y con ecos de igual intensidad, se separan
    ecos = [(2.0, 0, 2.0 ** 2), (3.8, 0, 3.8 ** 2)]
    d, a = fmcw.perfil(fmcw.senal_if(ecos, p), p)
    assert len(fmcw.picos(d, a, 0.3)) == 2


def test_fmcw_batido_proporcional_a_la_distancia():
    p = fmcw.Parametros()
    for R in (1.0, 3.0, 5.5):
        fb = 2 * p.S * R / fmcw.C
        d, a = fmcw.perfil(fmcw.senal_if([(R, 0, 1)], p), p)
        f_pico = d[a.argmax()] * 2 * p.S / fmcw.C
        assert f_pico == pytest.approx(fb, rel=0.03)


@pytest.mark.parametrize("v", [-2.0, -0.4, 0.7, 5.0])
def test_fmcw_velocidad_por_fase(v):
    p = fmcw.Parametros()
    assert fmcw.velocidad([(2.0, v, 1)], p) == pytest.approx(v, rel=0.03)
