"""Pruebas del modelo de motor paso a paso (capítulo 27).

  1. constante de tiempo, micropasos y error angular con carga;
  2. curva par–velocidad: plana hasta la esquina y decreciente después;
  3. rampas: trapezoidal y en S llegan a la distancia pedida y duran lo que
     dicen las fórmulas del capítulo; algoritmo de Austin de AccelStepper;
  4. resonancia: la frecuencia de oscilación simulada coincide con
     √(K/J)/2π y los micropasos quitan la pérdida de pasos del paso completo.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from control import paso_a_paso as pp  # noqa: E402

M = pp.MOTOR_EJEMPLO


def test_constante_de_tiempo():
    assert M.tau == pytest.approx(2.8e-3 / 1.5)
    assert M.pasos_vuelta == 200


def test_par_de_retencion_dos_fases():
    # dos fases a I_n en paso completo dan exactamente T_h
    ia, ib = pp.corrientes_micropaso(0, 1, I=math.sqrt(2) * M.I_n)
    assert M.km * math.hypot(float(ia), float(ib)) == pytest.approx(M.T_h)
    assert M.T_micro == pytest.approx(M.T_h / math.sqrt(2))


@pytest.mark.parametrize("m", [2, 4, 8, 16, 32, 256])
def test_micropasos_modulo_constante_y_pasos_iguales(m):
    k = np.arange(4 * m + 1)
    ia, ib = pp.corrientes_micropaso(k, m, I=1.5)
    assert np.allclose(np.hypot(ia, ib), 1.5)
    ang = np.unwrap(pp.angulo_equilibrio(ia, ib) * 50) / 50
    assert np.allclose(np.diff(ang), math.radians(1.8) / m)


def test_paso_completo_dos_fases_al_70_por_ciento():
    ia, ib = pp.corrientes_micropaso(np.arange(4), 1, I=1.0)
    assert np.allclose(np.abs(ia), 1 / math.sqrt(2))
    assert np.allclose(np.abs(ib), 1 / math.sqrt(2))


def test_error_por_carga_y_limite():
    e = pp.error_por_carga(0.1 * M.T_h, M.T_h)
    assert math.degrees(e) == pytest.approx(math.degrees(math.asin(0.1) / 50))
    # con el 10 % de carga el error ya es del orden de un micropaso de 1/16
    assert math.degrees(e) > 1.8 / 16
    with pytest.raises(ValueError):
        pp.error_por_carga(M.T_h, M.T_h)


def test_par_incremental():
    assert pp.par_incremental(1, 1.0) == pytest.approx(1.0)
    assert pp.par_incremental(16, 1.0) == pytest.approx(math.sin(math.pi / 32))


def test_curva_par_velocidad():
    f = np.linspace(10, 5000, 300)
    for V in (12, 24):
        T = pp.par_velocidad(M, V, f)
        assert T[0] == pytest.approx(M.T_h / math.sqrt(2))
        assert np.all(np.diff(T) <= 1e-12)          # nunca sube
        fc = pp.velocidad_esquina(M, V)
        assert pp.corriente_disponible(M, V, 0.9 * fc) == pytest.approx(M.I_n)
        assert pp.corriente_disponible(M, V, 1.2 * fc) < M.I_n
    # duplicar la tensión retrasa la esquina más del doble (la f.c.e.m. resta)
    assert pp.velocidad_esquina(M, 24) > 2 * pp.velocidad_esquina(M, 12)


def test_corriente_sin_inductancia_ni_fcem():
    m = pp.MotorPaP(R=2.0, L=1e-12, I_n=10.0, T_h=1e-9)
    # la fundamental de una onda cuadrada de ±12 V vale 4·12/π
    assert pp.corriente_disponible(m, 12, 1.0) == pytest.approx(4 * 12 / math.pi / 2.0,
                                                                rel=1e-6)


def test_tiempo_subida():
    t = pp.tiempo_subida(M, 24, 1.7)
    assert t == pytest.approx(-M.tau * math.log(1 - 1.5 * 1.7 / 24))
    # con tensión muy alta se acerca a L·I/V
    assert pp.tiempo_subida(M, 1e4, 1.7) == pytest.approx(M.L * 1.7 / 1e4, rel=1e-3)
    assert pp.tiempo_subida(M, 2.0, 1.7) == math.inf


def test_rampa_trapezoidal():
    t, x, v = pp.rampa_trapezoidal(3200, 3200, 6400, dt=1e-4)
    assert x[-1] == pytest.approx(3200, abs=1)
    assert t[-1] == pytest.approx(pp.duracion_trapezoidal(3200, 3200, 6400), abs=2e-4)
    assert v.max() == pytest.approx(3200, rel=1e-3)
    # triangular: no da tiempo a llegar a la velocidad máxima
    t, x, v = pp.rampa_trapezoidal(400, 3200, 6400, dt=1e-4)
    assert v.max() < 3200
    assert x[-1] == pytest.approx(400, abs=1)


def test_rampa_s_distancia_duracion_y_aceleracion():
    d, v, a, tj = 3200, 3200, 6400, 0.1
    t, x, vel, acc = pp.rampa_s(d, v, a, tj, dt=1e-4)
    assert x[-1] == pytest.approx(d, rel=1e-6)
    assert vel[-1] == pytest.approx(0, abs=1e-6)
    assert np.max(np.abs(acc)) == pytest.approx(a, rel=1e-6)
    # la rampa en S dura t_j más que la trapezoidal con la misma a y v
    assert t[-1] == pytest.approx(d / v + v / a + tj, rel=1e-6)


def test_traspaso_lineal_fastaccelstepper():
    # aceleración que crece lineal en el tiempo hasta a: v_h² = 1,5·a·s_h
    a, t_h = 5000.0, 0.05
    tt = np.linspace(0, t_h, 20001)
    acc = a * tt / t_h
    vel = np.concatenate([[0], np.cumsum((acc[1:] + acc[:-1]) / 2 * np.diff(tt))])
    pos = np.concatenate([[0], np.cumsum((vel[1:] + vel[:-1]) / 2 * np.diff(tt))])
    assert pp.velocidad_traspaso_lineal(a, pos[-1]) == pytest.approx(vel[-1], rel=1e-4)


def test_algoritmo_de_austin():
    c = pp.intervalos_austin(400, 6400)
    e = pp.intervalos_exactos(400, 6400)
    assert c[0] / e[0] == pytest.approx(0.676)
    assert abs(c[10] / e[10] - 1) < 1e-3
    # la suma de intervalos se parece al tiempo exacto √(2n/a)
    assert c.sum() == pytest.approx(math.sqrt(2 * 400 / 6400), rel=0.02)
    assert pp.intervalos_austin(400, 6400, v_max=1000).min() == pytest.approx(1e-3)


def test_frecuencia_natural_simulada():
    # un solo micropaso pequeño: el rotor oscila a √(K/J)/2π
    fn = pp.frecuencia_natural(M)
    # 0,01 pasos/s: solo hay un micropaso (en t = 0,39 s) dentro de la ventana
    sim = pp.simular_pasos(M, 0.01, 256, 0.45, zeta=0.0, dt=2e-6)
    sel = sim["t"] > 0.4
    sim = {k: v[sel] for k, v in sim.items()}
    e = sim["error"] - np.mean(sim["error"])
    cruces = np.where(np.diff(np.signbit(e)))[0]
    periodo = 2 * np.mean(np.diff(sim["t"][cruces]))
    assert 1 / periodo == pytest.approx(fn, rel=0.02)


def test_resonancia_paso_completo_frente_a_micropasos():
    fn = pp.frecuencia_natural(M, J_carga=M.J)
    f = 0.8 * fn
    completo = pp.simular_pasos(M, f, 1, 0.3, J_carga=M.J)
    micro = pp.simular_pasos(M, f, 16, 0.3, J_carga=M.J)
    assert pp.pasos_perdidos(completo) != 0
    assert pp.pasos_perdidos(micro) == 0
    assert pp.rizado_velocidad(micro, f, 0.1) < 0.1 * pp.rizado_velocidad(completo, f, 0.1)


def test_pierde_pasos_si_la_carga_supera_el_par():
    sim = pp.simular_pasos(M, 200, 16, 0.2, T_carga=1.2 * M.T_h)
    assert pp.pasos_perdidos(sim) > 0
    sim = pp.simular_pasos(M, 200, 16, 0.2, T_carga=0.3 * M.T_h)
    assert pp.pasos_perdidos(sim) == 0
