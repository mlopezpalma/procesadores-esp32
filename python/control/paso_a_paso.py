"""Motor paso a paso híbrido: física, micropasos, rampas y resonancia (capítulo 27).

Modelo de un motor bifásico híbrido con Nr dientes de rotor (Nr = 50 da 200
pasos por vuelta). Hipótesis, las del capítulo:
  - par senoidal: cada fase da T = −km·i·sen(Nr·θ − fase), sin par de
    retención magnético (detent) ni saturación;
  - con corrientes iA = I·cos(φ), iB = I·sen(φ), el par vale
    T = km·I·sen(φ − Nr·θ): el rotor sigue al ángulo eléctrico φ/Nr como un
    muelle angular de rigidez K = Nr·km·I alrededor del equilibrio;
  - el par de retención T_h de las hojas de datos se mide con las DOS fases
    a la corriente nominal I_n (vector de módulo √2·I_n), así que
    km = T_h/(√2·I_n); con micropasos senoidales de pico I_n el par máximo
    es T_h/√2 (el 70,71 % que usa el A4988 en paso completo es lo mismo
    visto al revés);
  - curva par–velocidad: la fase es una R–L con fuerza contraelectromotriz
    km·ω en fase con la corriente (par máximo); el puente puede dar como
    mucho una onda cuadrada de ±V, cuya fundamental vale 4·V/π.

Los números de MOTOR_EJEMPLO son una HIPÓTESIS del libro, del orden de un
NEMA 17 de 1,7 A; los de tu motor están en su hoja de datos.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class MotorPaP:
    """Parámetros de un paso a paso híbrido bifásico (SI)."""
    R: float = 1.5          # resistencia de una fase, Ω
    L: float = 2.8e-3       # inductancia de una fase, H
    I_n: float = 1.7        # corriente nominal por fase, A
    T_h: float = 0.40       # par de retención a I_n, N·m
    J: float = 5.4e-6       # inercia del rotor, kg·m²
    Nr: int = 50            # dientes del rotor -> 4·Nr pasos completos por vuelta

    @property
    def km(self) -> float:
        """Constante de par por fase (N·m/A) = constante de f.c.e.m. (V·s/rad).
        T_h se mide con las dos fases a I_n: T_h = √2·km·I_n."""
        return self.T_h / (math.sqrt(2) * self.I_n)

    @property
    def T_micro(self) -> float:
        """Par máximo con micropasos senoidales de pico I_n: T_h/√2."""
        return self.km * self.I_n

    @property
    def pasos_vuelta(self) -> int:
        return 4 * self.Nr

    @property
    def tau(self) -> float:
        """Constante de tiempo eléctrica L/R (s)."""
        return self.L / self.R


MOTOR_EJEMPLO = MotorPaP()


# ------------------------------------------------------------ micropasos

def corrientes_micropaso(k: np.ndarray | int, micropasos: int, I: float = 1.0
                         ) -> tuple[np.ndarray, np.ndarray]:
    """Corrientes de las fases A y B en el micropaso k (seno/coseno).

    Un paso completo son 90° eléctricos; con m micropasos por paso, cada
    micropaso avanza 90°/m. micropasos = 1 es el paso completo «dos fases»
    (corrientes ±I/√2 en las dos fases, como hace el A4988 al 70,71 %).
    micropasos = 0,5 no existe: el medio paso se pide con 2.
    """
    k = np.asarray(k, dtype=float)
    if micropasos == 1:
        fi = np.pi / 4 + k * np.pi / 2
    else:
        fi = k * (np.pi / 2) / micropasos
    return I * np.cos(fi), I * np.sin(fi)


def angulo_equilibrio(iA, iB, Nr: int = 50) -> np.ndarray:
    """Ángulo mecánico (rad) donde el par se anula sin carga: atan2(iB, iA)/Nr."""
    return np.arctan2(iB, iA) / Nr


def error_por_carga(T_carga: float, T_max: float, Nr: int = 50) -> float:
    """Desplazamiento angular (rad mecánicos) del rotor respecto a su consigna
    cuando arrastra un par de carga T_carga < T_max: asin(T_carga/T_max)/Nr."""
    if abs(T_carga) >= T_max:
        raise ValueError("la carga supera el par máximo: el motor pierde pasos")
    return math.asin(T_carga / T_max) / Nr


def par_incremental(micropasos: int, T_h: float) -> float:
    """Par que hay que vencer para mover el rotor un micropaso desde el
    equilibrio: T_h·sen(90°/m)."""
    return T_h * math.sin(math.pi / 2 / micropasos)


# ------------------------------------------------------- curva par-velocidad

def corriente_disponible(m: MotorPaP, V: float, pasos_s: float) -> float:
    """Amplitud de corriente por fase (A) que un bus de V voltios consigue a
    una velocidad dada en pasos completos por segundo, limitada a I_n.

    Fasores con la f.c.e.m. en fase con la corriente (ángulo de carga de 90°)
    y la fundamental de la onda cuadrada, U = 4·V/π:
        U² = (R·I + E)² + (X·I)²,  X = ωe·L,  E = km·ωm.
    """
    wm = 2 * math.pi * pasos_s / m.pasos_vuelta
    we = m.Nr * wm
    X, E, R = we * m.L, m.km * wm, m.R
    a = R * R + X * X
    b = 2 * R * E
    U = 4 * V / math.pi
    c = E * E - U * U
    disc = b * b - 4 * a * c
    if disc < 0 or c > 0:
        return 0.0
    I = (-b + math.sqrt(disc)) / (2 * a)
    return min(max(I, 0.0), m.I_n)


def par_velocidad(m: MotorPaP, V: float, pasos_s: np.ndarray) -> np.ndarray:
    """Par máximo (N·m) frente a la velocidad (pasos completos/s): km·I."""
    return np.array([m.km * corriente_disponible(m, V, f) for f in pasos_s])


def velocidad_esquina(m: MotorPaP, V: float) -> float:
    """Pasos/s a partir de los cuales la corriente ya no llega a I_n (bisección)."""
    lo, hi = 1.0, 1e6
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if corriente_disponible(m, V, mid) >= m.I_n * (1 - 1e-9):
            lo = mid
        else:
            hi = mid
    return lo


def tiempo_subida(m: MotorPaP, V: float, I: float) -> float:
    """Tiempo (s) para llevar la corriente de 0 a I con la tensión V aplicada
    a una R–L: −τ·ln(1 − R·I/V)."""
    if m.R * I >= V:
        return math.inf
    return -m.tau * math.log(1 - m.R * I / V)


# ---------------------------------------------------------------- rampas

def rampa_trapezoidal(d: float, v: float, a: float, dt: float = 1e-3
                      ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Perfil trapezoidal (o triangular si no da tiempo a llegar a v).

    d: distancia (pasos), v: velocidad máxima (pasos/s), a: aceleración
    (pasos/s²). Devuelve t, posición y velocidad muestreadas cada dt.
    """
    d_acel = v * v / (2 * a)
    if 2 * d_acel > d:              # triangular
        v = math.sqrt(a * d)
        d_acel = d / 2
    t_a = v / a
    t_c = (d - 2 * d_acel) / v
    T = 2 * t_a + t_c
    t = np.arange(0.0, T + dt / 2, dt)
    x = np.empty_like(t)
    vel = np.empty_like(t)
    for i, ti in enumerate(t):
        if ti < t_a:
            vel[i], x[i] = a * ti, 0.5 * a * ti * ti
        elif ti < t_a + t_c:
            vel[i], x[i] = v, d_acel + v * (ti - t_a)
        else:
            tr = min(ti - t_a - t_c, t_a)
            vel[i] = v - a * tr
            x[i] = d - d_acel + v * tr - 0.5 * a * tr * tr
    return t, x, vel


def duracion_trapezoidal(d: float, v: float, a: float) -> float:
    """Duración (s) de un movimiento trapezoidal: d/v + v/a (o 2·√(d/a))."""
    if v * v / a > d:
        return 2 * math.sqrt(d / a)
    return d / v + v / a


def rampa_s(d: float, v: float, a: float, t_j: float, dt: float = 1e-3
            ) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Perfil en S: la aceleración sube y baja en rampas de duración t_j
    (tirón constante j = a/t_j). Se integra numéricamente la aceleración por
    tramos y se escala el tramo de crucero para recorrer d exactamente.
    Devuelve t, posición, velocidad y aceleración. Supone v ≥ a·t_j y que la
    distancia da para llegar a v.
    """
    if v < a * t_j:
        raise ValueError("con este t_j no se llega a la aceleración máxima")
    t_amax = v / a - t_j            # tiempo con aceleración constante
    # distancia de la subida de velocidad (simétrica): v·(v/a + t_j)/2
    d_sub = v * (v / a + t_j) / 2
    if 2 * d_sub > d:
        raise ValueError("distancia corta para este perfil")
    t_c = (d - 2 * d_sub) / v
    tramos = [(t_j, +1), (t_amax, 0), (t_j, -1), (t_c, None),
              (t_j, -1), (t_amax, 0), (t_j, +1)]
    j = a / t_j
    t_l, x_l, v_l, a_l = [0.0], [0.0], [0.0], [0.0]
    acc, vel, pos, tt = 0.0, 0.0, 0.0, 0.0
    for dur, signo in tramos:
        n = max(1, round(dur / dt)) if dur > 0 else 0
        h = dur / n if n else 0
        for _ in range(n):
            jj = 0.0 if signo is None else signo * j
            acc_n = acc + jj * h
            vel_n = vel + (acc + acc_n) / 2 * h
            pos += (vel + vel_n) / 2 * h
            acc, vel, tt = acc_n, vel_n, tt + h
            t_l.append(tt); x_l.append(pos); v_l.append(vel); a_l.append(acc)
    return np.array(t_l), np.array(x_l), np.array(v_l), np.array(a_l)


def velocidad_traspaso_lineal(a: float, s_h: float) -> float:
    """FastAccelStepper, setLinearAcceleration(s_h): velocidad (pasos/s) a la
    que la aceleración lineal en el tiempo pasa a constante: √(1,5·a·s_h)."""
    return math.sqrt(1.5 * a * s_h)


def intervalos_austin(n: int, a: float, v_max: float | None = None
                      ) -> np.ndarray:
    """Intervalos entre pasos (s) del algoritmo de D. Austin que usa
    AccelStepper: c0 = 0,676·√(2/a), cn = c(n−1) − 2·c(n−1)/(4n + 1),
    limitado a 1/v_max."""
    c = np.empty(n)
    c[0] = 0.676 * math.sqrt(2.0 / a)
    for k in range(1, n):
        c[k] = c[k - 1] - 2.0 * c[k - 1] / (4.0 * k + 1)
    if v_max:
        c = np.maximum(c, 1.0 / v_max)
    return c


def intervalos_exactos(n: int, a: float) -> np.ndarray:
    """Intervalos exactos de una aceleración constante desde parado:
    t_k = √(2k/a), intervalo k = t_(k+1) − t_k."""
    k = np.arange(n + 1)
    t = np.sqrt(2 * k / a)
    return np.diff(t)


# ------------------------------------------------------------ resonancia

def frecuencia_natural(m: MotorPaP, J_carga: float = 0.0, I: float | None = None
                       ) -> float:
    """Frecuencia natural (Hz) de la oscilación del rotor alrededor de su
    equilibrio: √(K/J)/2π con K = Nr·km·I (pequeñas oscilaciones)."""
    I = m.I_n if I is None else I
    K = m.Nr * m.km * I
    return math.sqrt(K / (m.J + J_carga)) / (2 * math.pi)


def simular_pasos(m: MotorPaP, pasos_s: float, micropasos: int, t_final: float,
                  J_carga: float = 0.0, zeta: float = 0.05, T_carga: float = 0.0,
                  dt: float = 5e-6, I: float | None = None
                  ) -> dict[str, np.ndarray]:
    """Simula el rotor con corriente impuesta (controlador de corriente ideal).

    El ángulo eléctrico de consigna avanza a saltos: 90°/m cada 1/(m·pasos_s)
    segundos. J·θ'' = km·I·sen(φ − Nr·θ) − b·θ' − T_carga (con signo de la
    velocidad para el rozamiento seco T_carga). Semi-implícito, paso dt.
    El rozamiento viscoso b se da como amortiguamiento relativo ζ del muelle
    magnético: b = 2·ζ·√(K·J), K = Nr·km·I. ζ = 0,05 es una HIPÓTESIS (un
    motor real, sin carga, está poco amortiguado; mídelo con la respuesta a
    un paso).
    """
    I = m.I_n if I is None else I
    J = m.J + J_carga
    b = 2 * zeta * math.sqrt(m.Nr * m.km * I * J)
    n = int(t_final / dt)
    t = np.arange(n) * dt
    T_paso = 1.0 / (pasos_s * micropasos)
    k = np.floor(t / T_paso)
    if micropasos == 1:
        fi = np.pi / 4 + k * np.pi / 2
        theta0 = (np.pi / 4) / m.Nr
    else:
        fi = k * (np.pi / 2) / micropasos
        theta0 = 0.0
    th = np.empty(n)
    w = np.empty(n)
    x, v = theta0, 0.0
    kt = m.km * I
    for i in range(n):
        Tm = kt * math.sin(fi[i] - m.Nr * x)
        fr = T_carga * (1 if v > 0 else -1 if v < 0 else 0)
        v += (Tm - b * v - fr) / J * dt
        x += v * dt
        th[i], w[i] = x, v
    consigna = fi / m.Nr
    return {"t": t, "theta": th, "omega": w, "consigna": consigna,
            "error": th - consigna}


def pasos_perdidos(sim: dict[str, np.ndarray], Nr: int = 50) -> int:
    """Pasos completos perdidos al final: el error de ángulo en múltiplos de
    un periodo eléctrico (2π/Nr equivale a 4 pasos completos)."""
    err_el = sim["error"][-1] * Nr
    return int(round(-err_el / (np.pi / 2)))


def error_pico(sim: dict[str, np.ndarray], desde: float = 0.0) -> float:
    """Error angular máximo (rad mecánicos) a partir del instante `desde`."""
    sel = sim["t"] >= desde
    return float(np.max(np.abs(sim["error"][sel] - np.mean(sim["error"][sel]))))


def rizado_velocidad(sim: dict[str, np.ndarray], pasos_s: float, desde: float = 0.0,
                     pasos_vuelta: int = 200) -> float:
    """Desviación típica de la velocidad del rotor dividida por la velocidad
    media pedida (adimensional). Mide lo «a saltos» que gira: crece en la
    resonancia y baja con los micropasos."""
    sel = sim["t"] >= desde
    w_media = 2 * np.pi * pasos_s / pasos_vuelta
    return float(np.std(sim["omega"][sel]) / w_media)
