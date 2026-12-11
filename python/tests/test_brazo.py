"""Pruebas del brazo de 3 grados de libertad del capítulo 31.

  1. La directa por geometría y por Denavit-Hartenberg coinciden.
  2. directa(inversa(p)) = p en todo el espacio de trabajo, con el codo
     arriba y con el codo abajo.
  3. Lo inalcanzable se detecta: demasiado lejos, demasiado cerca y
     fuera de los límites de las articulaciones.
  4. El jacobiano numérico coincide con el analítico y su determinante
     se anula con el brazo estirado.
  5. Trayectorias: la quíntica empieza y acaba con velocidad nula y la
     cartesiana va en línea recta.
  6. brazo.h (proyectos 31a y 31b), compilado con g++, da lo mismo.
  7. El mando por serie funciona contra la placa simulada.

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

from robot.brazo import (BRAZO_EJEMPLO as B, Inalcanzable, directa, directa_dh, inversa,  # noqa: E402
                         jacobiano, pulsos, quintica, tray_articular, tray_cartesiana)
from robot.mando_brazo import EspSimulado, Mando, cuadrado, main  # noqa: E402

CABECERA = AQUI.parent.parent / "proyectos" / "31a-brazo-esp32servo" / "src"
RNG = np.random.default_rng(31)


def posturas_validas(n=300):
    q = []
    while len(q) < n:
        c = tuple(RNG.uniform(lo, hi) for lo, hi in zip(B.q_min, B.q_max))
        if abs(c[2]) > 0.05:                  # lejos de la singularidad q3 = 0
            q.append(c)
    return q


def test_geometria_y_dh_coinciden():
    for q in posturas_validas(100):
        assert np.allclose(directa(q), directa_dh(q), atol=1e-12)


@pytest.mark.parametrize("codo_arriba", [True, False])
def test_directa_de_inversa_es_identidad(codo_arriba):
    for q in posturas_validas():
        p = directa(q)
        qi = inversa(p, codo_arriba=codo_arriba, comprobar_limites=False)
        assert np.allclose(directa(qi), p, atol=1e-9)


def test_inversa_recupera_la_postura_con_codo_arriba():
    for q in posturas_validas():
        x, y, _ = directa(q)
        # Con la punta por detrás del eje de la base (ρ < 0 en el plano del
        # brazo) hay otra solución con la base girada 180°: se excluye
        if B.a2 * math.cos(q[1]) + B.a3 * math.cos(q[1] + q[2]) > 0.01:
            assert np.allclose(inversa(directa(q)), q, atol=1e-9)


@pytest.mark.parametrize("p", [(0.30, 0.0, 0.07),     # más lejos que a2 + a3 = 0,22 m
                               (0.0, 0.0, 0.07 + 0.01),  # más cerca que a3 − a2 = 0,02 m
                               (0.0, 0.0, -0.20)])
def test_inalcanzable_por_distancia(p):
    with pytest.raises(Inalcanzable, match="alcance"):
        inversa(p)


def test_inalcanzable_por_limites():
    # Detrás de la base (q1 = 180°): la base solo gira ±90°
    with pytest.raises(Inalcanzable, match="límites"):
        inversa((-0.15, 0.0, 0.10))


def test_jacobiano_y_singularidad():
    q = (0.3, 1.0, -1.2)
    J = jacobiano(q)
    h = 1e-7
    for j in range(3):
        dq = np.zeros(3)
        dq[j] = h
        num = (np.array(directa(np.add(q, dq))) - np.array(directa(np.subtract(q, dq)))) / (2 * h)
        assert np.allclose(J[:, j], num, atol=1e-6)
    rho = B.a2 * math.cos(q[1]) + B.a3 * math.cos(q[1] + q[2])
    assert np.linalg.det(J) == pytest.approx(-B.a2 * B.a3 * rho * math.sin(q[2]), rel=1e-9)
    assert abs(np.linalg.det(jacobiano((0.0, 0.5, 0.0)))) < 1e-15   # estirado


def test_quintica_suave():
    h = 1e-6
    assert quintica(0) == 0 and quintica(1) == 1 and quintica(0.5) == pytest.approx(0.5)
    for s in (0.0, 1.0):
        v = (quintica(min(1, s + h)) - quintica(max(0, s - h))) / h
        assert abs(v) < 1e-5
    t = tray_articular((0, 0.5, -1.0), (0.5, 1.5, -0.5), 1.0, 0.02)
    assert np.allclose(t[0], (0, 0.5, -1.0)) and np.allclose(t[-1], (0.5, 1.5, -0.5))


def test_cartesiana_en_linea_recta():
    p0, p1 = np.array((0.12, -0.05, 0.06)), np.array((0.15, 0.06, 0.12))
    q = tray_cartesiana(p0, p1, 1.0, 0.02)
    puntos = np.array([directa(qi) for qi in q])
    u = (p1 - p0) / np.linalg.norm(p1 - p0)
    desvio = np.linalg.norm(np.cross(puntos - p0, u), axis=1)
    assert desvio.max() < 1e-9


def test_pulsos_en_rango():
    for q in posturas_validas(50):
        assert all(500 <= us <= 2400 for us in pulsos(q))


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("arnes") / "arnes_brazo"
    subprocess.run([gpp, "-O2", "-std=c++17", "-I", str(CABECERA),
                    str(AQUI / "arnes_brazo.cpp"), "-o", str(exe)], check=True)
    return exe


def test_cpp_igual_que_python(arnes):
    puntos = [directa(q) for q in posturas_validas(60)]
    puntos += [(0.30, 0.0, 0.07), (-0.15, 0.0, 0.10)]
    qs = posturas_validas(20)
    entrada = "".join(f"i {x:.7f} {y:.7f} {z:.7f}\n" for x, y, z in puntos)
    entrada += "".join(f"d {a:.7f} {b:.7f} {c:.7f}\n" for a, b, c in qs)
    r = subprocess.run([str(arnes)], input=entrada, capture_output=True, text=True, check=True)
    salida = r.stdout.splitlines()
    for p, linea in zip(puntos, salida):
        try:
            q = inversa(p)
            partes = linea.split()
            assert partes[0] == "ok"
            assert np.allclose([float(v) for v in partes[1:]], q, atol=2e-3)
        except Inalcanzable as e:
            assert linea == ("alcance" if "alcance" in str(e) else "limites")
    for q, linea in zip(qs, salida[len(puntos):]):
        assert np.allclose([float(v) for v in linea.split()], directa(q), atol=1e-5)


def test_mando_contra_placa_simulada(capsys):
    mando = Mando(EspSimulado())
    r = mando.punta(150, 0, 60, 500)
    assert r[0].startswith("ok") and r[-1].startswith("fin")
    fin = [float(v) for v in r[-1].split()[1:]]
    assert np.allclose(fin, (150, 0, 60), atol=0.1)
    assert mando.punta(400, 0, 60)[-1] == "error inalcanzable"
    assert len(cuadrado(40)) == 5
    assert main(["--simular", "--cuadrado", "30"]) == 0
    assert "estado" in capsys.readouterr().out
