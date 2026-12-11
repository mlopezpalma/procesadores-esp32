"""Pruebas del paquete imu (capítulo 21).

1. Cada filtro, con datos sintéticos de verdad conocida, sigue los
   ángulos con un error acotado y converge desde un arranque erróneo.
2. El giróscopo solo deriva y el acelerómetro solo se engaña con las
   sacudidas: los filtros mejoran a los dos.
3. El mismo filtro en C++ (filtros_imu.h, compilado con g++ en el PC)
   da lo mismo que en Python, muestra a muestra.
4. La calibración de seis posiciones recupera escala, desalineación
   y offset de un sensor simulado.
5. El espectro encuentra las frecuencias de una vibración y el
   aliasing aparece donde predice la fórmula.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from imu import calibracion, espectro, filtros, sintetico  # noqa: E402

CABECERA = (AQUI.parent.parent / "proyectos" / "21e-fusion-de-sensores"
            / "include")
DATOS = sintetico.generar()
DT = 1 / DATOS["fs"]
FUERA = (DATOS["t"] >= 3) & ((DATOS["t"] < 8) | (DATOS["t"] >= 10.5))


def filtros_prueba(inicio=(0.0, 0.0)):
    return {"complementario": filtros.Complementario(DT, 0.5, inicio),
            "kalman": filtros.Kalman(DT, inicio),
            "madgwick": filtros.Madgwick(DT, 0.1, inicio)}


def rms(x):
    return float(np.sqrt(np.mean(np.asarray(x) ** 2)))


@pytest.mark.parametrize("nombre", ["complementario", "kalman",
                                    "madgwick"])
def test_filtro_sigue_la_verdad(nombre):
    est = filtros.ejecutar(filtros_prueba()[nombre], DATOS)
    ea = est[FUERA, 0] - DATOS["alabeo"][FUERA]
    ec = est[FUERA, 1] - DATOS["cabeceo"][FUERA]
    assert rms(ea) < 1.5 and rms(ec) < 1.5


@pytest.mark.parametrize("nombre", ["complementario", "kalman",
                                    "madgwick"])
def test_filtro_converge_desde_25_grados(nombre):
    # arranca en 0° con el alabeo verdadero en 25°
    est = filtros.ejecutar(filtros_prueba()[nombre], DATOS)
    err = np.abs(est[:, 0] - DATOS["alabeo"])
    assert err[0] > 20
    t = DATOS["t"]
    assert np.max(err[(t > 4) & (t < 8)]) < 2.0


def test_los_filtros_mejoran_a_cada_sensor_solo():
    gir = filtros.solo_giroscopo(DATOS, (DATOS["alabeo"][0],
                                         DATOS["cabeceo"][0]))
    acc = filtros.solo_acelerometro(DATOS)
    est = filtros.ejecutar(filtros_prueba()["kalman"], DATOS)
    t = DATOS["t"]
    final = t > 15
    # el giróscopo solo acumula el sesgo: más de 10° al final
    assert rms(gir[final, 0] - DATOS["alabeo"][final]) > 10
    sac = (t >= 8) & (t < 10)
    e_acc = rms(acc[sac, 1] - DATOS["cabeceo"][sac])
    e_kal = rms(est[sac, 1] - DATOS["cabeceo"][sac])
    assert e_kal < e_acc / 2


def test_cpp_igual_que_python(tmp_path):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path / "arnes"
    subprocess.run([gpp, "-O2", "-std=c++17", "-DFILTROS_IMU_DOBLE",
                    "-I", str(CABECERA),
                    str(AQUI / "arnes_filtros.cpp"),
                    "-o", str(exe)], check=True)
    csv = tmp_path / "imu.csv"
    sintetico.guardar_csv(DATOS, csv)
    r = subprocess.run([str(exe), str(DT), "0.5", "0.1", "0", "0"],
                       stdin=csv.open(), capture_output=True, text=True,
                       check=True)
    cpp = np.loadtxt(r.stdout.splitlines(), delimiter=",")
    leidos = np.loadtxt(csv, delimiter=",")
    datos = dict(DATOS, acel=leidos[:, 1:4], giro=leidos[:, 4:7])
    py = np.column_stack([filtros.ejecutar(f, datos)
                          for f in filtros_prueba().values()])
    assert cpp.shape == py.shape
    assert np.max(np.abs(cpp - py)) < 1e-6


def test_calibracion_seis_posiciones():
    M = np.array([[1.02, 0.01, -0.005],
                  [0.0, 0.97, 0.012],
                  [0.008, -0.01, 1.04]])
    b = np.array([0.035, -0.06, 0.09])
    verdad, medida = calibracion.simular(M, b)
    M2, b2 = calibracion.ajustar(verdad, medida)
    assert np.max(np.abs(M2 - M)) < 1e-3
    assert np.max(np.abs(b2 - b)) < 1e-3
    corr = calibracion.corregir(medida, M2, b2)
    assert rms(corr - verdad) < 0.005       # solo queda el ruido
    assert rms(medida - verdad) > 0.03   # sin calibrar: decenas de mg


def test_formula_de_bolsillo_coincide_si_no_hay_desalineacion():
    M = np.diag([1.02, 0.97, 1.04])
    b = np.array([0.035, -0.06, 0.09])
    medias = calibracion.POSICIONES @ M.T + b
    escala, offset = calibracion.simple(medias)
    assert np.allclose(escala, np.diag(M))
    assert np.allclose(offset, b)


def test_espectro_y_aliasing():
    fs = 1000.0
    t = np.arange(0, 2.048, 1 / fs)
    comp = [(48.3, 0.20), (96.6, 0.05), (312.0, 0.08)]
    x = espectro.vibracion(t, comp, ruido=0.01)
    f, a = espectro.espectro(x, fs)
    halladas = sorted(p[0] for p in espectro.picos(f, a, 3))
    for (fv, _), fh in zip(sorted(comp), halladas):
        assert abs(fv - fh) < 1.0
    # a 200 Hz, los 312 Hz aparecen en |312 − 2·200| = 88 Hz
    fs2 = 200.0
    t2 = np.arange(0, 10.24, 1 / fs2)
    x2 = espectro.vibracion(t2, comp)
    f2, a2 = espectro.espectro(x2, fs2)
    halladas2 = [p[0] for p in espectro.picos(f2, a2, 3)]
    assert espectro.alias(312.0, fs2) == pytest.approx(88.0)
    assert any(abs(h - 88.0) < 0.5 for h in halladas2)
