"""Simulador 2D de un robot diferencial con odometría (capítulo 29).

El simulador lleva dos poses a la vez:
- la REAL, que se mueve con los radios y la vía verdaderos y con el
  deslizamiento aleatorio de cada rueda contra el suelo;
- la ODOMÉTRICA, que calcula el programa del robot con las cuentas de los
  encoders y con los radios y la vía que él CREE (clase Odometria).

Modelo de cada rueda: su velocidad sigue a la pedida con un retraso de
primer orden de constante `tau_rueda` (el lazo PI de velocidad del
capítulo 26 cerrado) y se satura en ±w_rueda_max. El encoder mide el giro
de la rueda, no lo que avanza sobre el suelo: el deslizamiento no lo ve.

Deslizamiento: cada tramo ds de cada rueda se recorre con un error
gaussiano de varianza k²·|ds| (modelo clásico de errores no sistemáticos
de la odometría). Errores sistemáticos: los radios reales y la vía real
pueden ser distintos de los nominales.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable

import numpy as np

from .diferencial import ROBOT_EJEMPLO, Diferencial, Odometria, avanzar_pose, ruedas_desde_cuerpo


@dataclass(frozen=True)
class Errores:
    """Diferencias entre el robot real y el que cree el programa."""
    radio_i: float = 1.0     # radio real / nominal, rueda izquierda
    radio_d: float = 1.0     # radio real / nominal, rueda derecha
    via: float = 1.0         # vía real / nominal
    ruido_k: float = 0.0     # m^½: desviación del deslizamiento = k·√|ds|


def ordenes_cuadrado(lado: float = 1.0, v: float = 0.2, w: float = 1.0, vueltas: int = 1,
                     dt: float = 0.005) -> tuple[Callable[[float], tuple[float, float]], float]:
    """Órdenes (v, ω) para recorrer un cuadrado girando a la izquierda en el sitio.

    Devuelve la función del tiempo y la duración total. Cada lado dura lado/v
    y cada giro de 90°, (π/2)/ω. Las duraciones se redondean a múltiplos de dt
    y v y ω se reajustan para que cada lado mida `lado` y cada giro, 90° exactos.
    """
    t_lado = max(1, round(lado / v / dt)) * dt
    t_giro = max(1, round(math.pi / 2 / w / dt)) * dt
    v, w = lado / t_lado, (math.pi / 2) / t_giro
    t_tramo = t_lado + t_giro
    total = 4 * vueltas * t_tramo

    def orden(t: float) -> tuple[float, float]:
        if t >= total - 1e-9:
            return 0.0, 0.0
        fase = t - t_tramo * math.floor(t / t_tramo + 1e-9)
        return (v, 0.0) if fase < t_lado - 1e-9 else (0.0, w)
    return orden, total


def simular(ordenes, t_final: float, dt: float = 0.005, robot: Diferencial = ROBOT_EJEMPLO,
            errores: Errores = Errores(), tau_rueda: float = 0.0, cuantizar: bool = True,
            pose0=(0.0, 0.0, 0.0), semilla: int | None = 1, sub: int = 4,
            metodo_odometria: str = "arco") -> dict[str, np.ndarray]:
    """Simula el robot. `ordenes` es una función t → (v, ω) o un objeto con
    paso(pose_odometrica) → (v, ω, terminado), como PurePursuit.

    Devuelve t, la pose real (x, y, th), la odométrica (xo, yo, tho) y v, w pedidas.
    """
    rng = np.random.default_rng(semilla)
    r_real = (robot.radio * errores.radio_i, robot.radio * errores.radio_d)
    b_real = robot.via * errores.via
    odo = Odometria(robot.radio, robot.radio, robot.via, robot.cuentas_vuelta,
                    metodo=metodo_odometria, x=pose0[0], y=pose0[1], th=pose0[2])
    x, y, th = pose0
    wr = [0.0, 0.0]                 # velocidad de cada rueda (rad/s)
    giro = [0.0, 0.0]               # ángulo acumulado de cada rueda (rad)
    cuenta_prev = [0, 0]
    paso_cuenta = 2 * math.pi / robot.cuentas_vuelta
    h = dt / sub
    a = math.exp(-h / tau_rueda) if tau_rueda > 0 else 0.0
    n = int(round(t_final / dt))
    datos = {c: np.zeros(n + 1) for c in ("t", "x", "y", "th", "xo", "yo", "tho", "v", "w")}
    for c, val in zip(("x", "y", "th", "xo", "yo", "tho"), (*pose0, *pose0)):
        datos[c][0] = val
    terminado = False
    for j in range(n):
        t = j * dt
        if callable(ordenes):
            v, w = ordenes(t)
        else:
            v, w, terminado = ordenes.paso(odo.pose)
        datos["v"][j], datos["w"][j] = v, w
        ref = ruedas_desde_cuerpo(v, w, robot)
        for _ in range(sub):
            ds_rueda = [0.0, 0.0]
            for k in range(2):
                objetivo = max(-robot.w_rueda_max, min(robot.w_rueda_max, ref[k]))
                wr[k] = a * wr[k] + (1 - a) * objetivo
                dphi = wr[k] * h
                giro[k] += dphi
                ds = r_real[k] * dphi
                if errores.ruido_k:
                    ds += errores.ruido_k * math.sqrt(abs(ds)) * rng.standard_normal()
                ds_rueda[k] = ds
            x, y, th = avanzar_pose(x, y, th, (ds_rueda[0] + ds_rueda[1]) / 2,
                                    (ds_rueda[1] - ds_rueda[0]) / b_real)
        # El programa del robot lee los encoders una vez por periodo dt
        if cuantizar:
            cuenta = [math.floor(g / paso_cuenta) for g in giro]
        else:
            cuenta = [g / paso_cuenta for g in giro]
        odo.actualizar(cuenta[0] - cuenta_prev[0], cuenta[1] - cuenta_prev[1])
        cuenta_prev = cuenta
        for c, val in zip(("t", "x", "y", "th", "xo", "yo", "tho"), (t + dt, x, y, th, *odo.pose)):
            datos[c][j + 1] = val
        if terminado:
            for c in datos:
                datos[c] = datos[c][:j + 2]
            break
    return datos


def montecarlo_recta(longitud: float, n: int, ruido_k: float, robot: Diferencial = ROBOT_EJEMPLO,
                     pasos: int = 400, semilla: int = 7) -> dict[str, np.ndarray]:
    """Error de la odometría al final de una recta, repetido n veces (vectorizado).

    Solo errores no sistemáticos. La odometría cree que ha ido en línea recta
    (las dos ruedas giraron lo mismo), así que el error es la pose real.
    """
    rng = np.random.default_rng(semilla)
    ds = longitud / pasos
    x = np.zeros(n)
    y = np.zeros(n)
    th = np.zeros(n)
    for _ in range(pasos):
        dsi = ds + ruido_k * math.sqrt(ds) * rng.standard_normal(n)
        dsd = ds + ruido_k * math.sqrt(ds) * rng.standard_normal(n)
        d, dth = (dsi + dsd) / 2, (dsd - dsi) / robot.via
        a = th + dth / 2
        x += d * np.cos(a)
        y += d * np.sin(a)
        th += dth
    return {"ex": x - longitud, "ey": y, "eth": th}


def sigmas_teoricas(longitud: float, ruido_k: float, via: float) -> dict[str, float]:
    """Desviaciones típicas del error de odometría en una recta de longitud L.

    Cada rueda acumula un error de varianza k²·L. Entonces:
      σ_θ = (k/b)·√(2L)                 (paseo aleatorio del rumbo)
      σ_y = (k/b)·√(2/3)·L^{3/2}        (el rumbo equivocado se integra)
      σ_x = k·√(L/2)                    (media de las dos ruedas)
    Son de primer orden: σ_x deja de valer cuando el acortamiento del avance
    por el rumbo torcido, ≈ k²·L²/(2b²), deja de ser pequeño.
    """
    k, L, b = ruido_k, longitud, via
    return {"th": k / b * math.sqrt(2 * L), "y": k / b * math.sqrt(2 / 3) * L ** 1.5,
            "x": k * math.sqrt(L / 2)}
