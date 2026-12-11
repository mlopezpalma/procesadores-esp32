"""Motor sin escobillas (BLDC/PMSM): constantes, sensores Hall y seis pasos
(capítulo 28).

Hipótesis del modelo:
  - motor trifásico en estrella, imanes superficiales, f.c.e.m. de fase
    senoidal (PMSM) o trapezoidal ideal (BLDC) según la función;
  - las corrientes las impone el controlador (lazo de corriente ideal).

Relación entre kV y kT. Por conservación de la energía, en un motor ideal la
potencia eléctrica que absorbe la f.c.e.m. es la mecánica: e·i = T·ω. Si kV
(rpm/V) se define con la tensión ENTRE FASES DE PICO en vacío, para un motor
senoidal accionado con corrientes senoidales de amplitud I:
    kE(fase, pico) = 60 / (2π·kV·√3)          V·s/rad
    kT = (3/2)·kE(fase) = (√3/2)·60/(2π·kV) ≈ 8,27/kV    N·m/A (de pico)
"""
from __future__ import annotations

import math

import numpy as np

RPM_A_RADS = 2 * math.pi / 60


def ke_fase(kv_rpm_v: float) -> float:
    """Constante de f.c.e.m. de una fase (V·s/rad mecánico, de pico)."""
    return 1.0 / (kv_rpm_v * RPM_A_RADS * math.sqrt(3))


def kt_desde_kv(kv_rpm_v: float) -> float:
    """Constante de par (N·m por amperio de pico de fase): (3/2)·kE(fase)."""
    return 1.5 * ke_fase(kv_rpm_v)


def rpm_vacio(kv_rpm_v: float, v: float) -> float:
    """Velocidad en vacío ideal (rpm) con una tensión entre fases de pico v."""
    return kv_rpm_v * v


def erpm(rpm: float, pares_polos: int) -> float:
    """Revoluciones eléctricas por minuto: rpm·p."""
    return rpm * pares_polos


# --------------------------------------------------------------- sensores Hall

def hall_desde_angulo(theta_e) -> np.ndarray:
    """Código Hall (3 bits: HA·4 + HB·2 + HC) con los tres sensores a 120°
    eléctricos. Cada sensor vale 1 durante 180° eléctricos. Nunca da 0 ni 7.
    Los flancos caen 30° eléctricos después de cada cruce por cero de la
    f.c.e.m. de fase (la de la fase A cruza en θ = 0 y 180°): es la posición
    de montaje que deja el par entre cos 30° y 1 de su máximo."""
    th = np.mod(np.asarray(theta_e, float) - np.pi / 6, 2 * np.pi)
    ha = (np.mod(th, 2 * np.pi) < np.pi).astype(int)
    hb = (np.mod(th - 2 * np.pi / 3, 2 * np.pi) < np.pi).astype(int)
    hc = (np.mod(th + 2 * np.pi / 3, 2 * np.pi) < np.pi).astype(int)
    return ha * 4 + hb * 2 + hc


# Tabla de conmutación: código Hall -> (fase alta, fase baja); la tercera flota.
# Se construye a partir del sector eléctrico (60°) en el que está el rotor, de
# forma que la corriente cree un campo 90° ± 30° por delante del imán.
FASES = "ABC"


def _tabla() -> dict[int, tuple[str, str]]:
    tabla = {}
    for k in range(6):
        centro = np.pi / 6 + (k + 0.5) * np.pi / 3   # centro del sector k
        codigo = int(hall_desde_angulo(centro))
        # vector de corriente deseado: 90° por delante del eje del imán
        objetivo = centro + np.pi / 2
        mejor, err = None, 9.0
        for alta in range(3):
            for baja in range(3):
                if alta == baja:
                    continue
                # dirección del campo con corriente +I en «alta» y −I en «baja»
                ang_a, ang_b = alta * 2 * np.pi / 3, baja * 2 * np.pi / 3
                vx = math.cos(ang_a) - math.cos(ang_b)
                vy = math.sin(ang_a) - math.sin(ang_b)
                d = abs((math.atan2(vy, vx) - objetivo + np.pi) % (2 * np.pi) - np.pi)
                if d < err:
                    mejor, err = (FASES[alta], FASES[baja]), d
        tabla[codigo] = mejor
    return tabla


TABLA_SEIS_PASOS = _tabla()


def corrientes_seis_pasos(theta_e, I: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Corrientes de fase con conmutación en seis pasos guiada por los Hall:
    +I en la fase alta, −I en la baja y 0 en la que flota."""
    codigos = np.atleast_1d(hall_desde_angulo(theta_e))
    ia, ib, ic = (np.zeros(len(codigos)) for _ in range(3))
    for n, cod in enumerate(codigos):
        alta, baja = TABLA_SEIS_PASOS[int(cod)]
        for f, s in ((alta, I), (baja, -I)):
            {"A": ia, "B": ib, "C": ic}[f][n] = s
    return ia, ib, ic


def par_seis_pasos_senoidal(theta_e, I: float, p: int, ke: float) -> np.ndarray:
    """Par (N·m) de un motor con f.c.e.m. SENOIDAL alimentado en seis pasos:
    T = Σ kE·g_k(θ)·i_k, con g_k la forma de onda de la f.c.e.m. por unidad
    de velocidad. Oscila entre cos 30° y 1 veces su máximo."""
    th = np.asarray(theta_e, float)
    ia, ib, ic = corrientes_seis_pasos(th, I)
    # flujo de la fase k: ψ·cos(θ − k·120°); su derivada respecto a θ da la
    # forma de la f.c.e.m.: −sen(θ − k·120°) = cos(θ + 90° − k·120°)
    ga = np.cos(th + np.pi / 2)
    gb = np.cos(th + np.pi / 2 - 2 * np.pi / 3)
    gc = np.cos(th + np.pi / 2 + 2 * np.pi / 3)
    return ke * (ga * ia + gb * ib + gc * ic)


def rizado_relativo(T: np.ndarray) -> float:
    """(máx − mín)/máx."""
    return float((np.max(T) - np.min(T)) / np.max(T))
