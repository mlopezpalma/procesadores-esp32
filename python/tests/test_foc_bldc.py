"""Pruebas de las transformadas de Clarke y Park, la SVPWM y el modelo
BLDC (capítulo 28).

  1. Clarke y Park ida y vuelta devuelven las fases originales;
  2. corrientes senoidales -> par constante, y el par (3/2)·p·ψ·iq coincide
     con el que sale de la energía (Σ e·i / ω);
  3. la SVPWM no cambia las tensiones entre fases y sube la amplitud
     máxima de Vbus/2 a Vbus/√3;
  4. Hall: seis códigos, nunca 0 ni 7; seis pasos con f.c.e.m. senoidal ->
     rizado de par 1 − cos 30°;
  5. kT ≈ 8,27/kV.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from control import bldc, foc  # noqa: E402

TH = np.linspace(0, 4 * np.pi, 2001)


def test_clarke_ida_y_vuelta():
    rng = np.random.default_rng(1)
    a, b = rng.normal(size=500), rng.normal(size=500)
    c = -a - b                                   # sistema sin neutro
    a2, b2, c2 = foc.clarke_inversa(*foc.clarke(a, b, c))
    assert np.allclose([a2, b2, c2], [a, b, c])


def test_clarke_amplitud_invariante():
    a, b, c = foc.fases_senoidales(3.0, TH)
    al, be = foc.clarke(a, b, c)
    assert np.allclose(np.hypot(al, be), 3.0)


def test_park_ida_y_vuelta():
    rng = np.random.default_rng(2)
    al, be, th = rng.normal(size=(3, 500))
    al2, be2 = foc.park_inversa(*foc.park(al, be, th), th)
    assert np.allclose(al2, al) and np.allclose(be2, be)


def test_cadena_completa_fases_dq_fases():
    a, b, c = foc.fases_senoidales(2.0, TH, desfase=0.3)
    d, q = foc.park(*foc.clarke(a, b, c), TH)
    a2, b2, c2 = foc.clarke_inversa(*foc.park_inversa(d, q, TH))
    assert np.allclose([a2, b2, c2], [a, b, c])


def test_corrientes_senoidales_dan_d_q_constantes_y_par_constante():
    p, psi, I = 7, 0.01, 2.0
    a, b, c = foc.fases_senoidales(I, TH)
    d, q = foc.park(*foc.clarke(a, b, c), TH)
    assert np.allclose(d, 0, atol=1e-12) and np.allclose(q, I)
    T = foc.par(a, b, c, TH, p, psi)
    assert np.ptp(T) < 1e-12
    assert T[0] == pytest.approx(1.5 * p * psi * I)


def test_par_coincide_con_la_energia():
    p, psi = 7, 0.01
    for desfase in (0.0, 0.4, -1.0):
        a, b, c = foc.fases_senoidales(1.3, TH, desfase)
        assert np.allclose(foc.par(a, b, c, TH, p, psi),
                           foc.par_por_potencia(a, b, c, TH, p, psi))


def test_corriente_en_d_no_da_par():
    a, b, c = foc.fases_senoidales(2.0, TH, desfase=-np.pi / 2)
    assert np.allclose(foc.par(a, b, c, TH, 7, 0.01), 0, atol=1e-12)


def test_svpwm_no_cambia_tensiones_entre_fases():
    a, b, c = foc.fases_senoidales(5.0, TH)
    sa, sb, sc = foc.svpwm(a, b, c, 12.0)
    assert np.allclose(sa - sb, a - b) and np.allclose(sb - sc, b - c)


def test_svpwm_amplia_el_rango_lineal():
    v = 12.0
    assert foc.amplitud_maxima(foc.spwm, v) == pytest.approx(v / 2, rel=1e-6)
    assert foc.amplitud_maxima(foc.svpwm, v) == pytest.approx(v / math.sqrt(3), rel=1e-6)


def test_hexagono_y_sectores():
    vs = foc.vectores_base(12.0)
    assert all(math.hypot(*v) == pytest.approx(8.0) for v in vs)
    # el círculo inscrito en el hexágono tiene radio Vbus/√3
    assert 8.0 * math.cos(math.pi / 6) == pytest.approx(12 / math.sqrt(3))
    ang = np.radians([10, 70, 130, 190, 250, 310])
    assert list(foc.sector(np.cos(ang), np.sin(ang))) == [1, 2, 3, 4, 5, 6]


def test_hall_seis_codigos_validos():
    codigos = bldc.hall_desde_angulo(np.linspace(0, 2 * np.pi, 3601))
    assert sorted(set(codigos.tolist())) == [1, 2, 3, 4, 5, 6]
    # cada código dura 60° eléctricos y solo cambia un bit en cada flanco
    cambios = np.where(np.diff(codigos))[0]
    assert len(cambios) == 6
    for i in cambios:
        assert bin(int(codigos[i]) ^ int(codigos[i + 1])).count("1") == 1


def test_tabla_seis_pasos_usa_cada_par_de_fases_una_vez():
    pares = set(bldc.TABLA_SEIS_PASOS.values())
    assert len(pares) == 6
    assert all(alta != baja for alta, baja in pares)


def test_seis_pasos_rizado_de_par():
    th = np.linspace(0, 2 * np.pi, 7201)
    T = bldc.par_seis_pasos_senoidal(th, 1.0, 7, 1.0)
    assert bldc.rizado_relativo(T) == pytest.approx(1 - math.cos(math.pi / 6), abs=1e-3)
    assert T.min() > 0                                # siempre empuja hacia delante


def test_kt_desde_kv():
    assert bldc.kt_desde_kv(1.0) == pytest.approx(8.27, rel=1e-3)
    assert bldc.kt_desde_kv(1950) == pytest.approx(8.27 / 1950, rel=1e-3)
    # coherencia con el modelo FOC: kT = (3/2)·p·ψ con p·ψ = kE de fase
    assert bldc.kt_desde_kv(100) == pytest.approx(1.5 * bldc.ke_fase(100))
