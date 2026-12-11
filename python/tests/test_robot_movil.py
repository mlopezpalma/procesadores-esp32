"""Pruebas del robot diferencial del capítulo 29 (sin placa).

  1. La cinemática directa e inversa son inversas una de otra y limitar
     las ruedas conserva la curvatura.
  2. La odometría de un cuadrado vuelve al origen sin ruido ni errores
     sistemáticos, con y sin cuantizar los encoders.
  3. Un radio de rueda un 1 % mayor desvía la pose real, y la odometría
     no se entera.
  4. El error aleatorio crece como dicen las fórmulas (Monte Carlo).
  5. Pure pursuit converge a una recta desde 30 cm de error lateral y
     recorre un cuadrado y vuelve al punto de partida.
  6. El seguidor de línea: con kp crítico no sobreoscila, el control P
     deja el error v/(R·kp) en una curva y el PI lo anula.
  7. cinematica.h y persecucion.h (proyecto 29a), compilados con g++,
     dan lo mismo que Python.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from robot.diferencial import (ROBOT_EJEMPLO as RB, Odometria, cuerpo_desde_ruedas,  # noqa: E402
                               limitar_ruedas, ruedas_desde_cuerpo)
from robot.persecucion import PurePursuit, error_lateral  # noqa: E402
from robot.seguidor import ControlLinea, LineaCircular, Regleta, amortiguamiento, kp_critico, simular_seguidor  # noqa: E402
from robot.simulador import Errores, montecarlo_recta, ordenes_cuadrado, sigmas_teoricas, simular  # noqa: E402

CABECERAS = AQUI.parent.parent / "proyectos" / "29a-robot-diferencial" / "src"


@pytest.mark.parametrize("v,w", [(0.2, 0.0), (0.0, 1.5), (0.3, -2.0), (-0.1, 0.7)])
def test_cinematica_ida_y_vuelta(v, w):
    wi, wd = ruedas_desde_cuerpo(v, w)
    v2, w2 = cuerpo_desde_ruedas(wi, wd)
    assert v2 == pytest.approx(v, abs=1e-12) and w2 == pytest.approx(w, abs=1e-12)


def test_limitar_conserva_curvatura():
    v, w = limitar_ruedas(1.0, 4.0)
    wi, wd = ruedas_desde_cuerpo(v, w)
    assert max(abs(wi), abs(wd)) == pytest.approx(RB.w_rueda_max)
    assert w / v == pytest.approx(4.0)


@pytest.mark.parametrize("cuantizar", [False, True])
def test_cuadrado_vuelve_al_origen_sin_ruido(cuantizar):
    orden, total = ordenes_cuadrado(lado=1.0, v=0.2, w=1.0)
    d = simular(orden, total, cuantizar=cuantizar)
    # El robot real vuelve al origen y mira otra vez hacia +x
    assert math.hypot(d["x"][-1], d["y"][-1]) < 1e-6
    assert abs(d["th"][-1] - 2 * math.pi) < 1e-6
    # La odometría también (con encoder cuantizado, a menos de una cuenta)
    tol = 1e-6 if not cuantizar else 2 * math.pi * RB.radio / RB.cuentas_vuelta
    assert math.hypot(d["xo"][-1], d["yo"][-1]) < tol


def test_radio_distinto_desvia_y_la_odometria_no_lo_ve():
    orden, total = ordenes_cuadrado(lado=1.0, v=0.2, w=1.0)
    d = simular(orden, total, errores=Errores(radio_d=1.01))
    real = math.hypot(d["x"][-1], d["y"][-1])
    odo = math.hypot(d["xo"][-1], d["yo"][-1])
    assert real > 0.1          # más de 10 cm fuera del origen
    assert odo < 0.002         # y el robot cree que ha vuelto


def test_error_aleatorio_crece_como_la_teoria():
    k, L = 0.002, 4.0
    m = montecarlo_recta(L, 2000, k)
    s = sigmas_teoricas(L, k, RB.via)
    assert np.std(m["eth"]) == pytest.approx(s["th"], rel=0.08)
    assert np.std(m["ey"]) == pytest.approx(s["y"], rel=0.08)
    # σx = k·√(L/2) es de primer orden: vale mientras el acortamiento por el
    # rumbo torcido, ≈ k²·L²/(2b²), sea pequeño frente a él (L corto)
    m_corto = montecarlo_recta(0.5, 2000, k)
    assert np.std(m_corto["ex"]) == pytest.approx(sigmas_teoricas(0.5, k, RB.via)["x"], rel=0.1)
    # el error lateral crece como L^{3/2}: al doble de distancia, ×2,83
    m2 = montecarlo_recta(2 * L, 2000, k, semilla=8)
    assert np.std(m2["ey"]) / np.std(m["ey"]) == pytest.approx(2 ** 1.5, rel=0.1)


def test_pure_pursuit_converge_a_la_recta():
    camino = [(0.0, 0.0), (3.0, 0.0)]
    d = simular(PurePursuit(camino), 30.0, pose0=(0.0, 0.3, 0.0), tau_rueda=0.03)
    assert d["t"][-1] < 29.0                                   # llegó
    assert math.hypot(d["x"][-1] - 3.0, d["y"][-1]) < 0.035    # al final
    tramo = d["x"] > 1.5
    errores = [error_lateral(camino, x, y) for x, y in zip(d["x"][tramo], d["y"][tramo])]
    assert max(errores) < 0.01                                 # y sobre el camino


def test_pure_pursuit_cuadrado_cerrado():
    puntos = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 0)]
    d = simular(PurePursuit(puntos), 60.0, pose0=(0.0, -0.1, 0.3), tau_rueda=0.03)
    assert d["t"][-1] < 59.0
    assert math.hypot(d["x"][-1], d["y"][-1]) < 0.035
    # Recorta las esquinas, pero menos que la anticipación L = 0,25 m
    err = [error_lateral(puntos, x, y) for x, y in zip(d["x"][400:], d["y"][400:])]
    assert max(err) < 0.25 / 2


def test_seguidor_kp_critico_sin_sobreoscilar():
    v, reg = 0.3, Regleta()
    kp = kp_critico(v, reg.adelanto)
    assert amortiguamiento(kp, v, reg.adelanto)[1] == pytest.approx(1.0)
    d = simular_seguidor(ControlLinea(kp), v, 3.0, pose0=(0.0, 0.02, 0.0))
    e = d["e_real"]
    # Parte de −2 cm (línea a la derecha) y no cruza al otro lado más de 1 mm
    assert e[0] == pytest.approx(-0.02, abs=1e-3)
    assert e.max() < 0.003
    assert abs(e[-1]) < 0.5e-3


def test_seguidor_curva_p_deja_error_y_pi_lo_quita():
    v, R, reg = 0.3, 0.5, Regleta()
    kp = kp_critico(v, reg.adelanto)
    dp = simular_seguidor(ControlLinea(kp), v, 6.0, LineaCircular(R), pose0=(0, 0, 0))
    dpi = simular_seguidor(ControlLinea(kp, ki=2 * kp), v, 6.0, LineaCircular(R), pose0=(0, 0, 0))
    e_p = dp["e_real"][-300:].mean()
    assert e_p == pytest.approx(v / (R * kp), rel=0.15)
    assert abs(dpi["e_real"][-300:].mean()) < 0.1 * e_p


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("arnes") / "arnes_robot"
    subprocess.run([gpp, "-O2", "-std=c++17", "-I", str(CABECERAS),
                    str(AQUI / "arnes_robot.cpp"), "-o", str(exe)], check=True)
    return exe


def test_cpp_odometria_igual_que_python(arnes):
    rng = np.random.default_rng(5)
    deltas = rng.integers(-3, 25, size=(400, 2))
    odo = Odometria()
    for a, b in deltas:
        odo.actualizar(int(a), int(b))
    entrada = "".join(f"o {a} {b}\n" for a, b in deltas)
    r = subprocess.run([str(arnes)], input=entrada, capture_output=True, text=True, check=True)
    x, y, th = map(float, r.stdout.splitlines()[-1].split())
    assert (x, y, th) == pytest.approx(odo.pose, abs=2e-4)


def test_cpp_pure_pursuit_igual_que_python(arnes):
    puntos = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    d = simular(PurePursuit(puntos), 30.0, pose0=(0.0, -0.1, 0.3))
    poses = list(zip(d["xo"], d["yo"], d["tho"]))[:-1:5]
    pp = PurePursuit(puntos)
    esperado = [pp.paso(p) for p in poses]
    entrada = "r 4 " + " ".join(f"{x} {y}" for x, y in puntos) + "\n"
    entrada += "".join(f"p {x:.7f} {y:.7f} {th:.7f}\n" for x, y, th in poses)
    r = subprocess.run([str(arnes)], input=entrada, capture_output=True, text=True, check=True)
    cpp = [tuple(map(float, ln.split())) for ln in r.stdout.splitlines()]
    assert len(cpp) == len(esperado)
    for (v, w, fin), (vc, wc, finc) in zip(esperado, cpp):
        assert vc == pytest.approx(v, abs=2e-3) and wc == pytest.approx(w, abs=2e-2)
        assert bool(finc) == fin
