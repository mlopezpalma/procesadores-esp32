"""Gráficas de las medidas con matplotlib 3.10: en vivo y de un CSV.

SerieTemporal es un búfer circular (deque) sin nada de matplotlib:
lo comparten la gráfica en vivo, la aplicación del capítulo 58 y las
pruebas. GraficaViva redibuja cada `intervalo_ms` con FuncAnimation;
las medidas llegan por el hilo del transporte, así que solo se
apuntan en el búfer (con cerrojo) y se dibujan en el hilo de la
ventana, el único que puede tocarla.
"""
from __future__ import annotations

import threading
from collections import deque

from .mensajes import Medida


class SerieTemporal:
    def __init__(self, ventana_s: float = 60.0, maximo: int = 10000):
        self.ventana_s = ventana_s
        self.t: deque = deque(maxlen=maximo)
        self.v: deque = deque(maxlen=maximo)
        self.cerrojo = threading.Lock()

    def anadir(self, m: Medida) -> None:
        if m.temp is None:
            return
        with self.cerrojo:
            self.t.append(m.t_pc)
            self.v.append(m.temp)

    def ventana(self) -> tuple[list[float], list[float]]:
        """Segundos relativos al último dato (≤ 0) y valores."""
        with self.cerrojo:
            if not self.t:
                return [], []
            fin = self.t[-1]
            pares = [(t - fin, v) for t, v in zip(self.t, self.v)
                     if fin - t <= self.ventana_s]
        return [p[0] for p in pares], [p[1] for p in pares]

    def estadisticas(self) -> dict:
        _, v = self.ventana()
        if not v:
            return {"n": 0}
        media = sum(v) / len(v)
        return {"n": len(v), "min": min(v), "max": max(v),
                "media": media}


class GraficaViva:
    def __init__(self, serie: SerieTemporal, titulo: str = "",
                 intervalo_ms: int = 250):
        import matplotlib.pyplot as plt
        from matplotlib.animation import FuncAnimation
        self.serie = serie
        self.fig, self.ax = plt.subplots(figsize=(7, 3.5))
        (self.linea,) = self.ax.plot([], [], "k-", lw=1)
        self.ax.set_xlabel("tiempo (s, 0 = ahora)")
        self.ax.set_ylabel("temperatura (°C)")
        self.ax.set_title(titulo)
        self.ax.grid(True, color="0.85")
        self.anim = FuncAnimation(self.fig, self.actualizar,
                                  interval=intervalo_ms,
                                  cache_frame_data=False)

    def actualizar(self, _cuadro=None):
        x, y = self.serie.ventana()
        self.linea.set_data(x, y)
        if x:
            self.ax.set_xlim(-self.serie.ventana_s, 0)
            margen = max(0.5, (max(y) - min(y)) * 0.1)
            self.ax.set_ylim(min(y) - margen, max(y) + margen)
        return (self.linea,)


def dibujar_csv(ruta_csv, ruta_png) -> int:
    """Figura de un registro; devuelve cuántas medidas dibuja."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from .registro import leer
    medidas = [m for m in leer(ruta_csv) if m.temp is not None]
    if not medidas:
        raise ValueError("el CSV no tiene temperaturas")
    t0 = medidas[0].t_pc
    fig, ax = plt.subplots(figsize=(4.7, 2.4))
    ax.plot([m.t_pc - t0 for m in medidas], [m.temp for m in medidas],
            "k-", lw=0.8)
    ax.set_xlabel("tiempo (s)")
    ax.set_ylabel("temperatura (°C)")
    ax.grid(True, color="0.85")
    fig.tight_layout()
    fig.savefig(ruta_png, dpi=300)
    plt.close(fig)
    return len(medidas)
