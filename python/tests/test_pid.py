"""Pruebas del PID discreto con el motor simulado (capítulo 26).

  1. estabilidad: los polos del lazo P cruzan el círculo unidad en Ku, y la
     simulación converge por debajo y diverge por encima;
  2. la sintonía manual del libro cumple sobreoscilación < 5 % y error nulo,
     también con el encoder cuantizado;
  3. el anti-windup evita el exceso al saturar la tensión;
  4. el filtro de la derivada reduce el ruido de la salida;
  5. la acción integral anula el error con par de carga;
  6. la cascada posición → velocidad → corriente llega sin sobreoscilar.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from control.motor import MOTOR_EJEMPLO as M  # noqa: E402
from control.pid import (PID, PIDIncremental, ganancia_ultima, metricas,  # noqa: E402
                         polos_lazo_p, simular_cascada, simular_velocidad, ziegler_nichols)

DT = 1e-3          # lazo a 1 kHz, como en el proyecto 26b
VENTANA = 10       # velocidad por diferencia sobre 10 ms
CPR = 1320         # cuentas por vuelta de salida: 11 pulsos × 4 flancos × 30 de reductora
KP, KI = 0.6, 40.0  # sintonía manual del capítulo (V·s/rad y V/rad)


def escalon(valor, t0=0.01):
    return lambda t: valor if t >= t0 else 0.0


def test_ganancia_ultima_separa_estable_de_inestable():
    ku, tu = ganancia_ultima(M, DT, VENTANA)
    assert np.abs(polos_lazo_p(M, 0.9 * ku, DT, VENTANA)).max() < 1.0
    assert np.abs(polos_lazo_p(M, 1.1 * ku, DT, VENTANA)).max() > 1.0
    assert 5 * DT < tu < 0.2


def test_simulacion_confirma_ku():
    ku, _ = ganancia_ultima(M, DT, VENTANA)

    def amplitud_final(kp):
        d = simular_velocidad(M, PID(kp, 0, 0, DT, antiwindup="no"), escalon(1.0), 1.5, DT,
                              v_max=1e9, ventana=VENTANA)
        w = d["w_med"]
        return np.ptp(w[-200:]), np.ptp(w[len(w) // 2:len(w) // 2 + 200])

    final, medio = amplitud_final(0.8 * ku)
    assert final < 1e-3 * max(medio, 1e-9) or final < 1e-6
    final, medio = amplitud_final(1.2 * ku)
    assert final > medio


def test_ziegler_nichols_reglas():
    kp, ki, kd = ziegler_nichols(10.0, 0.02, "PID")
    assert (kp, ki, kd) == pytest.approx((6.0, 6.0 / 0.01, 6.0 * 0.0025))
    kp, ki, kd = ziegler_nichols(10.0, 0.024, "PI")
    assert (kp, ki, kd) == pytest.approx((4.5, 4.5 / 0.02, 0.0))


@pytest.mark.parametrize("cpr", [None, CPR])
def test_sintonia_manual_sobreoscilacion_bajo_umbral(cpr):
    c = PID(KP, KI, 0, DT, -12, 12)
    d = simular_velocidad(M, c, escalon(10.0), 0.6, DT, ventana=VENTANA, cuentas_por_vuelta=cpr)
    m = metricas(d["t"], d["w"], 10.0, 0.01)
    assert m["sobreoscilacion"] < 5.0
    assert abs(m["error_final"]) < 0.01 * 10.0


def test_zn_sobreoscila_mas_que_la_manual():
    ku, tu = ganancia_ultima(M, DT, VENTANA)
    kp, ki, _ = ziegler_nichols(ku, tu, "PI")
    zn = simular_velocidad(M, PID(kp, ki, 0, DT, -12, 12), escalon(10.0), 0.6, DT, ventana=VENTANA)
    man = simular_velocidad(M, PID(KP, KI, 0, DT, -12, 12), escalon(10.0), 0.6, DT, ventana=VENTANA)
    assert metricas(zn["t"], zn["w"], 10.0, 0.01)["sobreoscilacion"] > \
        metricas(man["t"], man["w"], 10.0, 0.01)["sobreoscilacion"] + 10.0


def frenazo(t):
    """Par de carga de 3 N·m en el eje de salida entre 0,2 y 0,5 s: «lo frenas con la mano»."""
    return 3.0 if 0.2 <= t < 0.5 else 0.0


@pytest.mark.parametrize("modo", ["condicional", "retrocalculo"])
def test_antiwindup_evita_el_exceso(modo):
    """Con el eje frenado la tensión satura a 12 V y la integral se carga sin límite.
    Al soltar, sin anti-windup el motor se embala hasta su velocidad máxima; con
    anti-windup, el exceso es mucho menor y dura menos."""
    kw = dict(ventana=VENTANA, tau_carga=frenazo)
    sin = simular_velocidad(M, PID(KP, KI, 0, DT, -12, 12, antiwindup="no"), 10.0, 1.0, DT, **kw)
    con = simular_velocidad(M, PID(KP, KI, 0, DT, -12, 12, antiwindup=modo), 10.0, 1.0, DT, **kw)
    tras = sin["t"] >= 0.5
    assert np.all(sin["u"][(sin["t"] > 0.3) & (sin["t"] < 0.5)] == 12.0)   # saturado
    assert sin["w"][tras].max() > 19.0                    # casi la velocidad en vacío a 12 V
    assert con["w"][tras].max() < sin["w"][tras].max() - 3.0
    assert np.sum(con["u"] >= 12.0) < 0.7 * np.sum(sin["u"] >= 12.0)


def test_forma_incremental_no_acumula():
    sin = simular_velocidad(M, PID(KP, KI, 0, DT, -12, 12, antiwindup="no"), 10.0, 1.0, DT,
                            ventana=VENTANA, tau_carga=frenazo)
    inc = simular_velocidad(M, PIDIncremental(KP, KI, 0, DT, -12, 12), 10.0, 1.0, DT,
                            ventana=VENTANA, tau_carga=frenazo)
    tras = inc["t"] >= 0.5
    assert inc["w"][tras].max() < sin["w"][tras].max() - 3.0


def test_filtro_de_derivada_reduce_ruido():
    """Con encoder cuantizado, la derivada sin filtro amplifica cada salto de una cuenta."""
    def ruido(tf):
        c = PID(KP, KI, 0.01, DT, -1e9, 1e9, tf=tf)
        d = simular_velocidad(M, c, 10.0, 0.4, DT, v_max=1e9, ventana=VENTANA, cuentas_por_vuelta=CPR)
        return np.std(np.diff(d["u"][200:]))
    assert ruido(0.005) < 0.5 * ruido(0.0)


def test_integral_anula_el_error_con_carga():
    carga = 0.05     # N·m en el eje de salida (≈ 1,7 mN·m en el motor)
    p = simular_velocidad(M, PID(KP, 0, 0, DT, -12, 12), 10.0, 0.6, DT, ventana=VENTANA, tau_carga=carga)
    pi = simular_velocidad(M, PID(KP, KI, 0, DT, -12, 12), 10.0, 0.6, DT, ventana=VENTANA, tau_carga=carga)
    assert abs(10.0 - p["w"][-100:].mean()) > 0.5
    assert abs(10.0 - pi["w"][-100:].mean()) < 0.05


def test_cascada_llega_sin_sobreoscilar():
    cp = PID(20.0, 0, 0, 5e-3, -15, 15)       # posición → velocidad (rad/s)
    cv = PID(0.3, 7.5, 0, 1e-3, -3, 3)        # velocidad → corriente (A)
    cc = PID(1.5, 2000.0, 0, 1e-4, -12, 12)   # corriente → tensión (V)
    d = simular_cascada(M, cp, cv, cc, escalon(3.0), 1.0, 1e-4)
    m = metricas(d["t"], d["theta"], 3.0, 0.01)
    assert m["sobreoscilacion"] < 2.0
    assert abs(m["error_final"]) < 0.01
    assert np.abs(d["i"]).max() <= 3.0 * 1.05     # el límite de corriente se respeta
