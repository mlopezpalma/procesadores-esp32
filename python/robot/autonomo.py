"""Simulación del robot autónomo completo del capítulo 75.

Junta lo que ya existe en el paquete: la cinemática y la odometría de
diferencial.py (capítulo 29), la máquina de estados de comportamiento.py
y un mundo 2D con una pista ovalada de cinta negra, obstáculos y personas.
Cada sensor se simula con su ritmo y su retraso, como en el firmware:

  control      200 Hz   ruedas con un retraso de primer orden (lazo PI)
  cámara        25 Hz   error de la línea a ``adelanto`` m, con 40 ms de retraso
  ToF           30 Hz   rayo hacia delante contra los obstáculos (círculos)
  radar         10 Hz   persona más cercana dentro del pasillo
  comportamiento 50 Hz  comportamiento.Comportamiento.paso()

Las hipótesis (geometría de la cámara, retrasos, ritmos) son las de la
tabla de tareas del capítulo; los valores reales se miden en placa.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import comportamiento as C
from .diferencial import ROBOT_EJEMPLO, Diferencial, avanzar_pose, limitar_ruedas, ruedas_desde_cuerpo


@dataclass(frozen=True)
class Pista:
    """Estadio: dos rectas de ``recta`` m unidas por semicírculos de radio ``radio``.

    La línea pasa por (0, 0) con rumbo +x y se recorre en sentido antihorario."""
    recta: float = 1.5
    radio: float = 0.5

    def mas_cercano(self, x: float, y: float) -> tuple[float, float]:
        """Punto de la línea más cercano a (x, y)."""
        L, R = self.recta, self.radio
        if 0 <= x <= L:            # zona de las rectas: y = 0 o y = 2R
            return (x, 0.0) if y < R else (x, 2 * R)
        cx = L if x > L else 0.0   # centro del semicírculo
        dx, dy = x - cx, y - R
        n = math.hypot(dx, dy) or 1e-12
        return cx + R * dx / n, R + R * dy / n

    def longitud(self) -> float:
        return 2 * self.recta + 2 * math.pi * self.radio


@dataclass(frozen=True)
class Camara:
    """Hipótesis: la cámara ve una franja de suelo a ``adelanto`` m del eje
    de las ruedas, de ``ancho`` m de lado a lado."""
    adelanto: float = 0.15
    ancho: float = 0.20
    periodo: float = 0.04      # s (25 fotogramas/s)
    retraso: float = 0.04      # s desde la captura hasta el resultado


@dataclass
class Obstaculo:
    x: float
    y: float
    radio: float = 0.05
    desde: float = 0.0         # s: aparece
    hasta: float = math.inf    # s: se quita

    def activo(self, t: float) -> bool:
        return self.desde <= t < self.hasta


@dataclass
class Persona:
    """Se mueve en línea recta de (x0, y0) con velocidad (vx, vy) entre t0 y t1."""
    x0: float
    y0: float
    vx: float
    vy: float
    t0: float = 0.0
    t1: float = math.inf

    def posicion(self, t: float):
        if not self.t0 <= t < self.t1:
            return None
        return self.x0 + self.vx * (t - self.t0), self.y0 + self.vy * (t - self.t0)


@dataclass
class Escenario:
    pista: Pista = field(default_factory=Pista)
    camara: Camara = field(default_factory=Camara)
    obstaculos: list = field(default_factory=list)
    personas: list = field(default_factory=list)
    ordenes: dict = field(default_factory=lambda: {0.1: C.ORDEN_AUTO})   # t (s) → orden
    mando: dict = field(default_factory=dict)      # t (s) → (v, ω) del mando
    inclinacion: dict = field(default_factory=dict)  # t (s) → grados a partir de t
    bateria: float = 12.0      # V al empezar
    descarga: float = 0.0      # V/s (hipótesis para la prueba de batería baja)
    pose0: tuple = (0.0, 0.0, 0.0)
    radio_robot: float = 0.10  # m: radio del círculo que ocupa el chasis
    pasillo: float = 0.50      # m: anchura del pasillo que vigila el radar
    tau_rueda: float = 0.05    # s: lazo PI de cada rueda cerrado
    tof_max: float = 2.0       # m: alcance del VL53L0X en modo largo (hipótesis)


def error_camara(esc: Escenario, x: float, y: float, th: float) -> tuple[bool, float]:
    """(vista, e): desplazamiento lateral de la línea en la franja de la cámara,
    normalizado a [−1, 1]; positivo si la línea queda a la izquierda."""
    cam = esc.camara
    px, py = x + cam.adelanto * math.cos(th), y + cam.adelanto * math.sin(th)
    qx, qy = esc.pista.mas_cercano(px, py)
    lateral = -(qx - px) * math.sin(th) + (qy - py) * math.cos(th)
    medio = cam.ancho / 2
    if math.hypot(qx - px, qy - py) > medio:     # la línea no cruza la franja
        return False, 0.0
    return True, lateral / medio


def distancia_tof(esc: Escenario, x: float, y: float, th: float, t: float) -> float:
    """Distancia del frontal del robot al primer obstáculo en el rayo de delante."""
    c, s = math.cos(th), math.sin(th)
    mejor = esc.tof_max
    for o in esc.obstaculos:
        if not o.activo(t):
            continue
        dx, dy = o.x - x, o.y - y
        a = dx * c + dy * s                    # a lo largo del rayo
        b2 = dx * dx + dy * dy - a * a         # distancia al rayo, al cuadrado
        if a > 0 and b2 <= o.radio ** 2:
            mejor = min(mejor, a - math.sqrt(o.radio ** 2 - b2) - esc.radio_robot)
    return max(0.0, mejor)


def distancia_persona(esc: Escenario, x: float, y: float, th: float, t: float) -> float:
    """Persona más cercana por delante y dentro del pasillo (como el filtro de sensores.cpp)."""
    c, s = math.cos(th), math.sin(th)
    mejor = math.inf
    for p in esc.personas:
        pos = p.posicion(t)
        if pos is None:
            continue
        dx, dy = pos[0] - x, pos[1] - y
        delante, lado = dx * c + dy * s, -dx * s + dy * c
        if delante > 0 and abs(lado) < esc.pasillo / 2:
            mejor = min(mejor, math.hypot(delante, lado))
    return mejor


def _ultimo(tabla: dict, t: float, defecto):
    claves = [k for k in tabla if k <= t + 1e-9]
    return tabla[max(claves)] if claves else defecto


def simular(esc: Escenario, t_final: float, robot: Diferencial = ROBOT_EJEMPLO,
            parametros: C.Parametros | None = None, dt: float = 0.005) -> dict:
    """Simula t_final segundos. Devuelve arrays muestreados cada dt y la lista de choques."""
    comp = C.Comportamiento(parametros or C.Parametros())
    x, y, th = esc.pose0
    wr = [0.0, 0.0]
    a = math.exp(-dt / esc.tau_rueda)
    v_ord = w_ord = 0.0
    ent = C.Entradas(t=0)
    pendientes = []                            # fotogramas en proceso: (t_listo, t_captura, vista, e)
    ordenes_hechas = set()
    n = int(round(t_final / dt))
    cols = ("t", "x", "y", "th", "v", "w", "estado", "e", "d_obst", "d_persona")
    datos = {c: np.zeros(n) for c in cols}
    choques = []
    for j in range(n):
        t = j * dt
        ms = int(round(t * 1000))
        # --- sensores, cada uno a su ritmo ---------------------------------------------
        if j % int(round(esc.camara.periodo / dt)) == 0:
            vista, e = error_camara(esc, x, y, th)
            pendientes.append((t + esc.camara.retraso, ms, vista, e))
        while pendientes and pendientes[0][0] <= t + 1e-9:
            _, t_cap, vista, e = pendientes.pop(0)
            ent.linea_vista, ent.e_linea, ent.t_linea = vista, e, t_cap
        if j % 7 == 0:                         # ≈ 30 Hz (35 ms)
            ent.d_obst, ent.t_obst = distancia_tof(esc, x, y, th, t), ms
        if j % 20 == 0:                        # 10 Hz
            ent.d_persona, ent.t_persona = distancia_persona(esc, x, y, th, t), ms
        ent.inclinacion = _ultimo(esc.inclinacion, t, 0.0)
        ent.v_bateria = esc.bateria - esc.descarga * t
        # --- comportamiento a 50 Hz -------------------------------------------------------
        if j % 4 == 0:
            ent.t = ms
            ent.orden = C.NINGUNA
            for k, o in esc.ordenes.items():
                if k <= t + 1e-9 and k not in ordenes_hechas:
                    ordenes_hechas.add(k)
                    ent.orden = o
            for k, (vm, wm) in esc.mando.items():
                if k <= t + 1e-9 < k + 0.02:
                    ent.v_mando, ent.w_mando, ent.t_mando = vm, wm, ms
            s = comp.paso(ent)
            v_ord, w_ord = limitar_ruedas(s.v, s.w, robot)
        # --- control a 200 Hz y física ------------------------------------------------------
        ref = ruedas_desde_cuerpo(v_ord, w_ord, robot)
        for k in range(2):
            wr[k] = a * wr[k] + (1 - a) * max(-robot.w_rueda_max, min(robot.w_rueda_max, ref[k]))
        ds = robot.radio * (wr[0] + wr[1]) / 2 * dt
        dth = robot.radio * (wr[1] - wr[0]) / robot.via * dt
        x, y, th = avanzar_pose(x, y, th, ds, dth)
        for o in esc.obstaculos:
            if o.activo(t) and math.hypot(o.x - x, o.y - y) < o.radio + esc.radio_robot:
                choques.append(t)
        vista, e_real = error_camara(esc, x, y, th)
        for c, val in zip(cols, (t, x, y, th, ds / dt, dth / dt, comp.estado,
                                 e_real if vista else np.nan, ent.d_obst, ent.d_persona)):
            datos[c][j] = val
    datos["choques"] = choques
    return datos


def error_lateral(esc: Escenario, datos: dict) -> np.ndarray:
    """Distancia del centro del robot a la línea en cada instante (m)."""
    return np.array([math.hypot(px - q[0], py - q[1]) for px, py in zip(datos["x"], datos["y"])
                     for q in [esc.pista.mas_cercano(px, py)]])


def tiempos_en_estado(datos: dict, dt: float = 0.005) -> dict[str, float]:
    """Segundos pasados en cada estado."""
    est = datos["estado"].astype(int)
    return {C.NOMBRES[k]: float(np.sum(est == k) * dt) for k in range(len(C.NOMBRES))}
