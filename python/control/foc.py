"""Control vectorial (FOC): transformadas de Clarke y Park y SVPWM (capítulo 28).

Convenios (los mismos que SimpleFOC 2.4.0, BLDCMotor.cpp):
  - Clarke «de amplitud invariante»: un sistema trifásico equilibrado de
    amplitud I da un vector (α, β) de módulo I.
        α = (2/3)·(a − b/2 − c/2)
        β = (b − c)/√3
    y su inversa  a = α,  b = −α/2 + (√3/2)·β,  c = −α/2 − (√3/2)·β.
  - Park: gira el vector al marco del rotor, con θ el ángulo ELÉCTRICO
    (pares de polos × ángulo mecánico):
        d =  α·cos θ + β·sen θ
        q = −α·sen θ + β·cos θ
  - Par de un motor de imanes superficiales (Ld = Lq):
        T = (3/2)·p·ψ·iq
    con p pares de polos y ψ el flujo del imán por fase (V·s/rad eléctrico).
  - SVPWM como inyección de secuencia cero «punto medio»: a las tres
    tensiones se les resta (máx + mín)/2. Las tensiones entre fases no
    cambian y la amplitud máxima de fase sin recortar sube de Vbus/2 a Vbus/√3.
"""
from __future__ import annotations

import math

import numpy as np

RAIZ3 = math.sqrt(3.0)


def clarke(a, b, c):
    """(a, b, c) -> (α, β), amplitud invariante."""
    a, b, c = np.asarray(a, float), np.asarray(b, float), np.asarray(c, float)
    alfa = (2.0 / 3.0) * (a - 0.5 * b - 0.5 * c)
    beta = (b - c) / RAIZ3
    return alfa, beta


def clarke_inversa(alfa, beta):
    """(α, β) -> (a, b, c); la suma a + b + c es siempre 0."""
    alfa, beta = np.asarray(alfa, float), np.asarray(beta, float)
    a = alfa
    b = -0.5 * alfa + (RAIZ3 / 2) * beta
    c = -0.5 * alfa - (RAIZ3 / 2) * beta
    return a, b, c


def park(alfa, beta, theta):
    """(α, β) -> (d, q) en el marco del rotor (θ eléctrico, rad)."""
    co, se = np.cos(theta), np.sin(theta)
    d = alfa * co + beta * se
    q = -alfa * se + beta * co
    return d, q


def park_inversa(d, q, theta):
    """(d, q) -> (α, β)."""
    co, se = np.cos(theta), np.sin(theta)
    alfa = d * co - q * se
    beta = d * se + q * co
    return alfa, beta


def fases_senoidales(I: float, theta, desfase: float = 0.0):
    """Corrientes de un sistema trifásico equilibrado que va 90° por delante
    del eje d (corriente toda en q si desfase = 0):
        ia = I·cos(θ + 90° + desfase), ib y ic con −120° y +120°."""
    th = np.asarray(theta, float) + np.pi / 2 + desfase
    return (I * np.cos(th), I * np.cos(th - 2 * np.pi / 3),
            I * np.cos(th + 2 * np.pi / 3))


def par(ia, ib, ic, theta, p: int, psi: float):
    """Par (N·m) a partir de las corrientes de fase: (3/2)·p·ψ·iq."""
    alfa, beta = clarke(ia, ib, ic)
    _, q = park(alfa, beta, theta)
    return 1.5 * p * psi * q


def par_por_potencia(ia, ib, ic, theta, p: int, psi: float):
    """El mismo par, calculado por energía: Σ e·i / ω con la f.c.e.m.
    senoidal de cada fase e = −ψ·ω_e·sen(θ − k·120°). Sirve para comprobar
    que (3/2)·p·ψ·iq no es una definición sino física."""
    th = np.asarray(theta, float)
    # f.c.e.m. por unidad de velocidad mecánica: p·ψ·(−sen) en cada fase
    ea = -p * psi * np.sin(th)
    eb = -p * psi * np.sin(th - 2 * np.pi / 3)
    ec = -p * psi * np.sin(th + 2 * np.pi / 3)
    return ea * ia + eb * ib + ec * ic


def svpwm(va, vb, vc, v_bus: float):
    """Tensiones de fase con inyección de secuencia cero (punto medio) y
    centradas en Vbus/2, como SimpleFOC con modulation_centered. Devuelve las
    tensiones (0…Vbus) que se escriben en el PWM."""
    va, vb, vc = (np.asarray(x, float) for x in (va, vb, vc))
    vmax = np.maximum(np.maximum(va, vb), vc)
    vmin = np.minimum(np.minimum(va, vb), vc)
    cero = -(vmax + vmin) / 2
    return va + cero + v_bus / 2, vb + cero + v_bus / 2, vc + cero + v_bus / 2


def spwm(va, vb, vc, v_bus: float):
    """PWM senoidal sin inyección: solo se centra en Vbus/2."""
    return (np.asarray(va, float) + v_bus / 2, np.asarray(vb, float) + v_bus / 2,
            np.asarray(vc, float) + v_bus / 2)


def amplitud_maxima(modulador, v_bus: float, n: int = 3600) -> float:
    """Mayor amplitud de fase (V) que cabe en 0…Vbus sin recortar (bisección)."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    lo, hi = 0.0, v_bus
    for _ in range(60):
        m = 0.5 * (lo + hi)
        a, b, c = fases_senoidales(m, th)
        sa, sb, sc = modulador(a, b, c, v_bus)
        dentro = all(np.all((s >= -1e-12) & (s <= v_bus + 1e-12)) for s in (sa, sb, sc))
        lo, hi = (m, hi) if dentro else (lo, m)
    return lo


def sector(alfa, beta) -> np.ndarray:
    """Sector del hexágono (1…6) del vector (α, β): cada 60° desde α."""
    ang = np.mod(np.arctan2(beta, alfa), 2 * np.pi)
    return (np.floor(ang / (np.pi / 3)).astype(int) % 6) + 1


def vectores_base(v_bus: float) -> list[tuple[float, float]]:
    """Los seis vectores activos del inversor (α, β), módulo (2/3)·Vbus."""
    out = []
    for k in range(6):
        ang = k * np.pi / 3
        out.append(((2 / 3) * v_bus * math.cos(ang), (2 / 3) * v_bus * math.sin(ang)))
    return out
