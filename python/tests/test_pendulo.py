"""Pruebas del robot de equilibrio del capítulo 30 (modelo no lineal, sin placa).

  1. El modelo linealizado tiene un polo inestable, y sin control el robot
     se cae desde 5°.
  2. Los polos de la cascada y del LQR, a 500 Hz, están dentro del círculo unidad.
  3. La simulación NO lineal recupera el equilibrio desde 5° con la cascada
     y con el LQR, sin salirse de la tensión de la batería.
  4. Con la IMU simulada (sesgo y ruido) también; el ángulo estimado queda
     desviado ≈ sesgo·τ, como en el capítulo 21, y el lazo de velocidad lo absorbe.
  5. Aguanta un empujón y sigue una referencia de velocidad.
  6. A 500 Hz y a 100 Hz es estable; a 50 Hz, no (polos y simulación).
  7. equilibrio.h (proyecto 30a), compilado con g++, da la misma tensión
     que las clases Cascada y Lqr de Python.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from robot.pendulo import (ROBOT_EQUILIBRIO as P, Cascada, ImuSimulada, Lqr, ganancia_lqr,  # noqa: E402
                           linealizar, polo_pendulo_simple, polos_cascada, polos_lqr, se_cae, simular)

GRADO = math.radians(1)


def cascada(**cambios):
    g = dict(kp_a=80.0, kd_a=10.0, kp_v=0.8, ki_v=0.8)
    g.update(cambios)
    return Cascada(**g)


def test_un_polo_inestable_y_sin_control_se_cae():
    A, _ = linealizar(P)
    lam = np.linalg.eigvals(A)
    inestables = lam[lam.real > 1e-6]
    assert len(inestables) == 1
    # más lento que el péndulo con las ruedas quietas: la reductora «arrastra»
    assert 0 < inestables[0].real < polo_pendulo_simple(P)

    class SinControl:
        def actualizar(self, *a):
            return 0.0
    d = simular(SinControl(), 3.0)
    assert se_cae(d, 3.0)


def test_polos_dentro_del_circulo_a_500_hz():
    assert np.abs(polos_cascada(cascada())).max() < 1
    assert np.abs(polos_lqr(ganancia_lqr())).max() < 1


@pytest.mark.parametrize("ctrl", ["cascada", "lqr"])
def test_recupera_desde_5_grados(ctrl):
    c = cascada() if ctrl == "cascada" else Lqr(ganancia_lqr())
    d = simular(c, 4.0, th0_grados=5.0)
    assert not se_cae(d, 4.0)
    tarde = d["t"] > 1.5
    assert np.abs(d["th"][tarde]).max() < 0.5 * GRADO
    assert np.abs(d["x"]).max() < 0.10          # no se escapa más de 10 cm
    assert np.abs(d["u"]).max() <= P.V_bat + 1e-9


def test_con_imu_simulada_sesgo_y_ruido():
    imu = ImuSimulada(tau=0.5, sesgo=math.radians(1.0), ruido_giro=math.radians(0.1),
                      ruido_acel=0.05)
    d = simular(cascada(), 6.0, imu=imu)
    assert not se_cae(d, 6.0)
    tarde = d["t"] > 3.0
    assert np.abs(d["th"][tarde]).max() < 0.5 * GRADO
    desvio = np.mean(d["th_est"][tarde] - d["th"][tarde])
    assert desvio == pytest.approx(math.radians(1.0) * 0.5, rel=0.1)   # sesgo·τ
    assert abs(np.mean(d["v"][tarde])) < 0.01                          # y no se va


def test_empujon_y_referencia_de_velocidad():
    d = simular(cascada(), 5.0, th0_grados=0.0, empujon=(1.0, 0.1, 3.0))
    assert not se_cae(d, 5.0) and abs(d["v"][-1]) < 0.01
    d = simular(cascada(), 5.0, th0_grados=0.0, v_ref=lambda t: 0.3 if t > 1 else 0.0)
    assert not se_cae(d, 5.0) and d["v"][-1] == pytest.approx(0.3, abs=0.01)


@pytest.mark.parametrize("f,estable", [(500, True), (100, True), (50, False)])
def test_frecuencia_del_lazo(f, estable):
    dt = 1 / f
    c = cascada(dt=dt, divisor=max(1, round(f / 100)))
    assert (np.abs(polos_cascada(c, dt=dt)).max() < 1) == estable
    d = simular(c, 4.0, dt=dt, sub=max(4, round(2000 / f)))
    assert (not se_cae(d, 4.0)) == estable


@pytest.mark.parametrize("lqr", [False, True])
def test_cpp_equilibrio_igual_que_python(lqr, tmp_path):
    import shutil
    import subprocess
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    aqui = Path(__file__).resolve().parent
    exe = tmp_path / "arnes_equilibrio"
    subprocess.run([gpp, "-O2", "-std=c++17", "-I",
                    str(aqui.parent.parent / "proyectos" / "30a-equilibrio" / "src"),
                    str(aqui / "arnes_equilibrio.cpp"), "-o", str(exe)], check=True)
    # Entradas tomadas de una simulación real del lazo, para recorrer valores con sentido
    d = simular(cascada(), 2.0, th0_grados=8.0, empujon=(1.0, 0.1, 2.0))
    dth = np.gradient(d["th"], d["t"])
    entradas = list(zip(d["th"], dth, d["v"], np.where(d["t"] > 1.5, 0.2, 0.0)))
    py = cascada() if not lqr else Lqr(np.array([[-4.169, -51.74, -38.08, -5.572]]))
    esperado = [py.actualizar(*e) for e in entradas]
    texto = "".join(f"{a:.7f} {b:.7f} {c:.7f} {e:.7f}\n" for a, b, c, e in entradas)
    r = subprocess.run([str(exe), "1" if lqr else "0", "0.002", "5"], input=texto,
                       capture_output=True, text=True, check=True)
    cpp = np.array([float(x) for x in r.stdout.split()])
    # float de 32 bits frente a double: unos mV sobre ±12 V
    assert np.max(np.abs(cpp - np.array(esperado))) < 1e-2
