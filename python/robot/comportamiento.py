"""Máquina de estados del robot autónomo de dos núcleos (capítulo 75).

Es la misma lógica que comportamiento.h del proyecto 75a, línea a línea,
para que las pruebas comparen las dos con las mismas entradas. Cada
llamada a paso() recibe lo que saben los sensores y el mando en ese
instante y devuelve el estado y la orden (v, ω) para la tarea de control.

Estados:
  ESPERA       parado; espera una orden
  MANUAL       obedece al mando del móvil (Web Bluetooth)
  SIGUE_LINEA  automático: la cámara da el error de la línea y un PD gira
  BUSCA_LINEA  automático: línea perdida; gira hacia donde se vio
  OBSTACULO    automático: algo a menos de d_parada; parado hasta que se quite
  PERSONA      automático: el radar ve a alguien en el pasillo; parado
  FALLO        vuelco, batería baja o un sensor mudo; solo sale con REARMAR

Prioridades (de mayor a menor): fallo, orden del usuario, persona,
obstáculo, línea. Convenios: ω > 0 gira a la izquierda; el error de la
línea e ∈ [−1, 1] es positivo si la línea está a la izquierda.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

ESPERA, MANUAL, SIGUE_LINEA, BUSCA_LINEA, OBSTACULO, PERSONA, FALLO = range(7)
NOMBRES = ("espera", "manual", "sigue_linea", "busca_linea", "obstaculo",
           "persona", "fallo")
AUTOMATICOS = (SIGUE_LINEA, BUSCA_LINEA, OBSTACULO, PERSONA)

# Órdenes del usuario (mando BLE o MQTT)
NINGUNA, PARAR, ORDEN_MANUAL, ORDEN_AUTO, REARMAR = range(5)

# Motivos de fallo
SIN_FALLO, VUELCO, BATERIA, TOF_MUDO, CAMARA_MUDA, RADAR_MUDO = range(6)


@dataclass
class Parametros:
    """Los mismos valores por defecto que comportamiento.h (hipótesis del libro)."""
    v_crucero: float = 0.25      # m/s
    kp: float = 3.0              # rad/s por unidad de error
    kd: float = 0.15             # rad/s por unidad de error y segundo
    d_parada: float = 0.15       # m: por debajo, OBSTACULO
    d_lento: float = 0.60        # m: por encima, velocidad de crucero
    d_libre: float = 0.30        # m: obstáculo quitado (histéresis)
    f_min: float = 0.2           # fracción mínima de v_crucero antes de parar
    t_libre: int = 1000          # ms libre antes de seguir
    w_busqueda: float = 2.0      # rad/s al buscar la línea
    t_busqueda: int = 4000       # ms buscando antes de rendirse
    d_persona: float = 1.0       # m: persona más cerca → PERSONA
    t_persona: int = 2000        # ms sin persona para seguir
    t_mando: int = 500           # ms sin órdenes del mando → parar
    t_datos: int = 300           # ms: edad máxima de ToF, cámara y radar
    inclinacion_max: float = 30.0  # grados
    v_bateria_min: float = 10.5  # V (3 celdas a 3,5 V)


@dataclass
class Entradas:
    t: int                        # ms desde el arranque
    orden: int = NINGUNA
    v_mando: float = 0.0          # m/s, última orden del mando
    w_mando: float = 0.0          # rad/s
    t_mando: int = 0              # ms de la última orden del mando
    linea_vista: bool = False
    e_linea: float = 0.0          # [−1, 1], + = línea a la izquierda
    t_linea: int = 0              # ms del fotograma de esa medida
    d_obst: float = math.inf      # m (ToF)
    t_obst: int = 0               # ms de esa medida
    d_persona: float = math.inf   # m (radar), inf = nadie en el pasillo
    t_persona: int = 0            # ms de la última trama del radar
    inclinacion: float = 0.0      # grados (IMU)
    v_bateria: float = 12.0       # V


@dataclass
class Salida:
    estado: int
    v: float
    w: float
    motivo: int


def factor_distancia(d: float, p: Parametros) -> float:
    """0 hasta d_parada; de f_min a 1 entre d_parada y d_lento; 1 más allá.

    Sin el escalón f_min el robot se acercaría a d_parada cada vez más
    despacio y no llegaría nunca: la velocidad sería proporcional a lo que
    falta y la distancia decaería como una exponencial."""
    if d <= p.d_parada:
        return 0.0
    f = (d - p.d_parada) / (p.d_lento - p.d_parada)
    return min(1.0, max(p.f_min, f))


@dataclass
class Comportamiento:
    p: Parametros = field(default_factory=Parametros)
    estado: int = ESPERA
    motivo: int = SIN_FALLO
    _sentido: float = 1.0         # hacia dónde se vio la línea
    _t_estado: int = 0            # ms en que se entró en el estado
    _t_libre: int = 0             # ms desde que el obstáculo está lejos
    _t_ult_persona: int = 0
    _e_prev: float = 0.0
    _t_linea_prev: int = -1
    _deriv: float = 0.0

    def _ir(self, nuevo: int, t: int) -> None:
        if nuevo != self.estado:
            self.estado, self._t_estado = nuevo, t

    def paso(self, e: Entradas) -> Salida:
        p, t = self.p, e.t
        # 1. Fallos: mandan sobre todo lo demás
        motivo = SIN_FALLO
        if abs(e.inclinacion) > p.inclinacion_max:
            motivo = VUELCO
        elif e.v_bateria < p.v_bateria_min:
            motivo = BATERIA
        elif self.estado in AUTOMATICOS and t - e.t_obst > p.t_datos:
            motivo = TOF_MUDO
        elif self.estado in AUTOMATICOS and t - e.t_linea > p.t_datos:
            motivo = CAMARA_MUDA
        elif self.estado in AUTOMATICOS and t - e.t_persona > p.t_datos:
            motivo = RADAR_MUDO
        if motivo != SIN_FALLO:
            self.motivo = motivo
            self._ir(FALLO, t)
            return Salida(FALLO, 0.0, 0.0, motivo)
        if self.estado == FALLO:
            if e.orden != REARMAR:
                return Salida(FALLO, 0.0, 0.0, self.motivo)
            self.motivo = SIN_FALLO
            self._ir(ESPERA, t)
        # 2. Órdenes del usuario
        if e.orden == PARAR:
            self._ir(ESPERA, t)
        elif e.orden == ORDEN_MANUAL:
            self._ir(MANUAL, t)
        elif e.orden == ORDEN_AUTO and self.estado in (ESPERA, MANUAL):
            self._ir(BUSCA_LINEA, t)
        # 3. Derivada del error con cada fotograma nuevo
        if e.linea_vista and e.t_linea != self._t_linea_prev:
            if self._t_linea_prev >= 0 and e.t_linea > self._t_linea_prev:
                dt = (e.t_linea - self._t_linea_prev) / 1000.0
                self._deriv = (e.e_linea - self._e_prev) / dt
            self._e_prev, self._t_linea_prev = e.e_linea, e.t_linea
            self._sentido = 1.0 if e.e_linea >= 0 else -1.0
        # 4. Persona y obstáculo en los estados automáticos
        if self.estado in AUTOMATICOS:
            if e.d_persona < p.d_persona:
                self._t_ult_persona = t
                self._ir(PERSONA, t)
            elif self.estado == SIGUE_LINEA and e.d_obst < p.d_parada:
                self._t_libre = t
                self._ir(OBSTACULO, t)
        v = w = 0.0
        if self.estado == MANUAL:
            if t - e.t_mando <= p.t_mando:
                v, w = e.v_mando, e.w_mando
                if v > 0:   # hacia delante, el ToF también frena
                    v *= factor_distancia(e.d_obst, p)
        elif self.estado == PERSONA:
            if t - self._t_ult_persona >= p.t_persona:
                self._ir(BUSCA_LINEA, t)
        elif self.estado == OBSTACULO:
            if e.d_obst < p.d_libre:
                self._t_libre = t
            elif t - self._t_libre >= p.t_libre:
                self._ir(BUSCA_LINEA, t)
        if self.estado == BUSCA_LINEA:
            if e.linea_vista:
                self._ir(SIGUE_LINEA, t)
            elif t - self._t_estado >= p.t_busqueda:
                self._ir(ESPERA, t)
            else:
                w = self._sentido * p.w_busqueda
        if self.estado == SIGUE_LINEA:
            if not e.linea_vista:
                self._ir(BUSCA_LINEA, t)
                w = self._sentido * p.w_busqueda
            else:
                v = (p.v_crucero * factor_distancia(e.d_obst, p)
                     * (1.0 - 0.5 * abs(e.e_linea)))
                w = p.kp * e.e_linea + p.kd * self._deriv
        return Salida(self.estado, v, w, SIN_FALLO)
