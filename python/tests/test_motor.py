"""Pruebas del modelo del motor de continua (capítulo 25).

Comprueban la simulación frente a la solución analítica:
  1. régimen permanente con y sin par de carga;
  2. respuesta al escalón punto a punto;
  3. balance de potencias en régimen;
  4. PWM con frenado: la media sigue a D·V y el rizado cumple la fórmula;
  5. PWM con rueda libre: conducción discontinua y velocidad mayor.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from control.motor import (MOTOR_EJEMPLO as M, Planta, constantes_tiempo,  # noqa: E402
                           regimen_permanente, respuesta_escalon, rizado_corriente,
                           simular, simular_pwm)


@pytest.mark.parametrize("v,carga", [(12.0, 0.0), (6.0, 0.0), (12.0, 2e-3), (-9.0, -1e-3)])
def test_regimen_permanente_frente_a_analitico(v, carga):
    tm = constantes_tiempo(M)["tau_m"]
    d = simular(M, v, 1e-4, int(20 * tm / 1e-4), tau_carga=carga)
    i_inf, w_inf = regimen_permanente(M, v, carga)
    assert d["w"][-1] == pytest.approx(w_inf, rel=1e-6)
    assert d["i"][-1] == pytest.approx(i_inf, rel=1e-6)


def test_respuesta_escalon_punto_a_punto():
    dt = 5e-5
    d = simular(M, 12.0, dt, 1000)
    i_a, w_a = respuesta_escalon(M, 12.0, d["t"])
    assert np.max(np.abs(d["w"] - w_a)) < 1e-6 * np.max(np.abs(w_a))
    assert np.max(np.abs(d["i"] - i_a)) < 1e-6 * np.max(np.abs(i_a))


def test_corriente_de_arranque_menor_que_bloqueo():
    """El pico real no llega a V/R porque la f.c.e.m. crece mientras sube la corriente."""
    d = simular(M, 12.0, 1e-5, 3000)
    pico = d["i"].max()
    assert 0.7 * 12.0 / M.R < pico < 12.0 / M.R
    # la corriente sube con τe y cae con τm: el pico está entre las dos
    c = constantes_tiempo(M)
    t_pico = d["t"][d["i"].argmax()]
    assert c["tau_e"] < t_pico < c["tau_m"]


def test_balance_de_potencias_en_regimen():
    v, carga = 12.0, 3e-3
    i, w = regimen_permanente(M, v, carga)
    p_elec = v * i
    p_mec = M.b * w ** 2 + carga * w
    assert p_elec == pytest.approx(M.R * i ** 2 + p_mec, rel=1e-12)


def test_planta_en_eje_de_salida():
    p = Planta(M, 1e-4)
    for _ in range(int(0.2 / 1e-4)):
        p.paso(12.0)
    assert p.velocidad == pytest.approx(regimen_permanente(M, 12.0)[1] / M.N, rel=1e-4)


def test_pwm_con_freno_sigue_a_la_media_y_al_rizado():
    V, D, f = 12.0, 0.5, 20e3
    d = simular_pwm(M, V, D, f, 0.12, modo="freno", sub=100)
    n_per = 100
    ultimo = slice(-20 * n_per, None)
    w_med = d["w"][ultimo].mean()
    assert w_med == pytest.approx(regimen_permanente(M, D * V)[1], rel=0.01)
    i = d["i"][-n_per:]
    assert i.max() - i.min() == pytest.approx(rizado_corriente(M, V, D, f), rel=0.1)


def test_rueda_libre_conduccion_discontinua():
    """Con decaimiento rápido la bobina se descarga contra −V: la corriente se anula
    en cada periodo (conducción discontinua), el par medio cae y la velocidad ya no
    es proporcional a D."""
    V, D, f = 12.0, 0.3, 20e3
    lento = simular_pwm(M, V, D, f, 0.15, modo="freno", sub=100)
    rapido = simular_pwm(M, V, D, f, 0.15, modo="rueda_libre", sub=100)
    assert rapido["w"][-2000:].mean() < 0.5 * lento["w"][-2000:].mean()
    assert np.mean(rapido["i"][-2000:] == 0.0) > 0.2
