"""Reconocedor de gestos de un dedo (capítulo 36): toque, pulsación larga, arrastre y deslizamientos.

Es la misma máquina de estados que proyectos/36a-cyd-resistiva/src/gestos.h; la prueba
tests/test_tactil.py compila el C++ con g++ y comprueba que los dos dan los mismos eventos.

Entrada: una muestra cada pocos milisegundos (t_ms, tocando, x, y) en píxeles.
Antirrebote: el dedo no se da por levantado hasta que pasan SOLTAR_MS sin contacto;
en un panel resistivo la presión fluctúa y la lectura se corta unos milisegundos.
"""
from __future__ import annotations

from dataclasses import dataclass, field

# Umbrales (los mismos que en gestos.h)
SOLTAR_MS = 40          # tiempo sin contacto para dar el dedo por levantado
MOVER_PX = 10           # desplazamiento a partir del cual deja de ser un toque
LARGA_MS = 600          # pulsación larga: quieto al menos este tiempo
DESLIZA_PX = 40         # distancia mínima de un deslizamiento
DESLIZA_PX_MS = 0.3     # velocidad media mínima de un deslizamiento (px/ms)

NADA, TOQUE, LARGA, ARRASTRE, IZQUIERDA, DERECHA, ARRIBA, ABAJO = range(8)
NOMBRES = ["nada", "toque", "larga", "arrastre", "izquierda", "derecha", "arriba", "abajo"]


@dataclass
class Gestos:
    estado: int = 0            # 0 libre, 1 tocando, 2 soltando (esperando el antirrebote)
    t0: int = 0                # instante del primer contacto
    x0: int = 0
    y0: int = 0
    x: int = 0
    y: int = 0
    t_ultimo: int = 0          # último instante con contacto
    movido: bool = False
    larga_dada: bool = False
    eventos: list = field(default_factory=list)

    def actualizar(self, t: int, tocando: bool, x: int = 0, y: int = 0) -> int:
        if self.estado == 0:
            if tocando:
                self.estado, self.t0, self.x0, self.y0, self.x, self.y = 1, t, x, y, x, y
                self.t_ultimo, self.movido, self.larga_dada = t, False, False
            return NADA
        if tocando:
            self.estado, self.x, self.y, self.t_ultimo = 1, x, y, t
            if not self.movido and (abs(x - self.x0) > MOVER_PX or abs(y - self.y0) > MOVER_PX):
                self.movido = True
            if self.movido:
                return ARRASTRE
            if not self.larga_dada and t - self.t0 >= LARGA_MS:
                self.larga_dada = True
                return LARGA
            return NADA
        # sin contacto
        if self.estado == 1:
            self.estado = 2
            return NADA
        if t - self.t_ultimo < SOLTAR_MS:
            return NADA
        self.estado = 0
        return self._al_soltar()

    def _al_soltar(self) -> int:
        dx, dy = self.x - self.x0, self.y - self.y0
        dur = max(1, self.t_ultimo - self.t0)
        if not self.movido:
            return NADA if self.larga_dada else TOQUE
        if abs(dx) >= abs(dy):
            if abs(dx) >= DESLIZA_PX and abs(dx) / dur >= DESLIZA_PX_MS:
                return DERECHA if dx > 0 else IZQUIERDA
        elif abs(dy) >= DESLIZA_PX and abs(dy) / dur >= DESLIZA_PX_MS:
            return ABAJO if dy > 0 else ARRIBA
        return NADA


def procesar(muestras) -> list[tuple[int, int]]:
    """Devuelve [(t, evento)] sin los arrastres repetidos (solo el primero de cada tramo)."""
    g, salida, previo = Gestos(), [], NADA
    for t, toca, x, y in muestras:
        ev = g.actualizar(t, toca, x, y)
        if ev != NADA and not (ev == ARRASTRE and previo == ARRASTRE):
            salida.append((t, ev))
        previo = ev
    return salida


def trazo(t0: int, x0: float, y0: float, x1: float, y1: float, dur_ms: int, paso_ms: int = 10,
          cortes: tuple = ()) -> list[tuple[int, bool, int, int]]:
    """Muestras de un dedo que va de (x0, y0) a (x1, y1) en dur_ms y se levanta.
    cortes: instantes relativos en los que el panel pierde el contacto una muestra (rebote)."""
    m = []
    for k in range(0, dur_ms + 1, paso_ms):
        a = k / dur_ms if dur_ms else 1.0
        m.append((t0 + k, k not in cortes, round(x0 + a * (x1 - x0)), round(y0 + a * (y1 - y0))))
    for k in range(1, 8):
        m.append((t0 + dur_ms + k * paso_ms, False, 0, 0))
    return m


DOBLE_MS = 300
DOBLE = 8                    # ejercicio 36.9: doble toque


def doble_toque(muestras) -> list[tuple[int, int]]:
    """Como procesar(), pero dos toques a menos de DOBLE_MS dan DOBLE en el segundo."""
    salida, previo = [], None
    for t, ev in procesar(muestras):
        if ev == TOQUE and previo is not None and t - previo < DOBLE_MS:
            salida.append((t, DOBLE))
            previo = None
            continue
        if ev == TOQUE:
            previo = t
        salida.append((t, ev))
    return salida
