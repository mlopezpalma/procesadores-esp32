"""Algoritmos de visión del capítulo 67, en NumPy.

Son la referencia de vision.h (proyecto 67a): las pruebas comparan
los dos sobre las mismas imágenes. Mismas reglas que el C++:
- Otsu: clases [0, t] y [t+1, 255]; el primer máximo si hay empate;
- media 3x3 con redondeo ((s + 4) // 9) y borde copiado;
- Sobel |Gx| + |Gy| saturado a 255 y borde a 0;
- manchas con conectividad 4, en el orden de su primer píxel.
Las imágenes son arrays uint8 de forma (alto, ancho).
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass

import numpy as np


def histograma(img: np.ndarray) -> np.ndarray:
    return np.bincount(img.ravel(), minlength=256).astype(np.int64)


def umbral_otsu(h: np.ndarray) -> int:
    """El t que maximiza d² / (w0·w1), con d = N·S0 - w0·ST."""
    h = np.asarray(h, dtype=np.int64)
    k = np.arange(256, dtype=np.int64)
    n, suma_t = int(h.sum()), int((k * h).sum())
    w0 = np.cumsum(h)[:255]
    s0 = np.cumsum(k * h)[:255]
    w1 = n - w0
    validos = (w0 > 0) & (w1 > 0)
    d = (n * s0 - w0 * suma_t).astype(np.float64)
    v = np.full(255, -1.0)
    v[validos] = d[validos] * d[validos] / (w0[validos] * w1[validos])
    return int(np.argmax(v))          # argmax: el primer máximo


def umbralizar(img: np.ndarray, t: int) -> np.ndarray:
    return np.where(img > t, 255, 0).astype(np.uint8)


def _vecindad(img: np.ndarray):
    """Las nueve vistas desplazadas del interior (sin el borde)."""
    a = img.astype(np.int32)
    alto, ancho = a.shape
    return {(dy, dx): a[1 + dy:alto - 1 + dy, 1 + dx:ancho - 1 + dx]
            for dy in (-1, 0, 1) for dx in (-1, 0, 1)}


def media3x3(img: np.ndarray) -> np.ndarray:
    v = _vecindad(img)
    out = img.copy()
    out[1:-1, 1:-1] = (sum(v.values()) + 4) // 9
    return out


NUCLEO_GX = np.array([[-1, 0, 1], [-2, 0, 2], [-1, 0, 1]])
NUCLEO_GY = NUCLEO_GX.T


def sobel(img: np.ndarray) -> np.ndarray:
    v = _vecindad(img)
    gx = sum(NUCLEO_GX[dy + 1, dx + 1] * v[(dy, dx)] for dy, dx in v)
    gy = sum(NUCLEO_GY[dy + 1, dx + 1] * v[(dy, dx)] for dy, dx in v)
    out = np.zeros_like(img)
    out[1:-1, 1:-1] = np.minimum(np.abs(gx) + np.abs(gy), 255)
    return out


def diferencia(a: np.ndarray, b: np.ndarray, umbral: int):
    m = np.abs(a.astype(np.int16) - b.astype(np.int16)) > umbral
    return np.where(m, 255, 0).astype(np.uint8), int(m.sum())


@dataclass
class Mancha:
    area: int
    xmin: int
    ymin: int
    xmax: int
    ymax: int
    suma_x: int
    suma_y: int

    @property
    def centroide(self) -> tuple[float, float]:
        return self.suma_x / self.area, self.suma_y / self.area


def manchas(mascara: np.ndarray, area_min: int = 1) -> list[Mancha]:
    """Relleno por inundación (BFS) desde cada píxel aún sin visitar."""
    alto, ancho = mascara.shape
    activo = mascara > 0
    visto = np.zeros_like(activo)
    res = []
    for y0, x0 in zip(*np.nonzero(activo)):      # orden de lectura
        if visto[y0, x0]:
            continue
        cola = deque([(int(y0), int(x0))])
        visto[y0, x0] = True
        ys, xs = [], []
        while cola:
            y, x = cola.popleft()
            ys.append(y)
            xs.append(x)
            for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1),
                           (y, x + 1)):
                if (0 <= yy < alto and 0 <= xx < ancho
                        and activo[yy, xx] and not visto[yy, xx]):
                    visto[yy, xx] = True
                    cola.append((yy, xx))
        if len(xs) >= area_min:
            res.append(Mancha(len(xs), min(xs), min(ys), max(xs),
                              max(ys), sum(xs), sum(ys)))
    return res


def rgb565_a_rgb(datos: np.ndarray) -> np.ndarray:
    """Bytes RGB565 (alto primero) -> array (alto, ancho, 3) 8 bits."""
    p = (datos[..., 0].astype(np.int32) << 8) | datos[..., 1]
    r5, g6, b5 = p >> 11, (p >> 5) & 63, p & 31
    return np.stack([(r5 << 3) | (r5 >> 2), (g6 << 2) | (g6 >> 4),
                     (b5 << 3) | (b5 >> 2)], axis=-1)


def rgb_a_rgb565(rgb: np.ndarray) -> np.ndarray:
    r, g, b = (rgb[..., i].astype(np.int32) for i in range(3))
    p = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
    return np.stack([p >> 8, p & 255], axis=-1).astype(np.uint8)


def a_hsv(rgb: np.ndarray):
    """Matiz 0-359, saturación y valor 0-255, en enteros como el C++."""
    r, g, b = (rgb[..., i].astype(np.int64) for i in range(3))
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    d = mx - mn
    s = np.where(mx > 0, 255 * d // np.maximum(mx, 1), 0)
    dd = np.maximum(d, 1)
    h = np.where(mx == r, (60 * (g - b) + 360 * d) // dd % 360,
                 np.where(mx == g, (60 * (b - r) + 120 * d) // dd,
                          (60 * (r - g) + 240 * d) // dd))
    h = np.where(d == 0, 0, h)
    return h, s, mx


def mascara_color(rgb565: np.ndarray, h_min: int, h_max: int,
                  s_min: int, v_min: int):
    h, s, v = a_hsv(rgb565_a_rgb(rgb565))
    if h_min <= h_max:
        en_matiz = (h >= h_min) & (h <= h_max)
    else:                                 # da la vuelta por el 0 (rojo)
        en_matiz = (h >= h_min) | (h <= h_max)
    m = en_matiz & (s >= s_min) & (v >= v_min)
    return np.where(m, 255, 0).astype(np.uint8), int(m.sum())


def bandas_linea(gris: np.ndarray, filas: int, n_bandas: int,
                 umbral: int):
    """[(cuenta, suma_x)] de la banda cercana (abajo) a la lejana."""
    alto, _ = gris.shape
    paso = filas // n_bandas
    res = []
    for k in range(n_bandas):
        y1 = alto - k * paso
        ys, xs = np.nonzero(gris[y1 - paso:y1] < umbral)
        res.append((len(xs), int(xs.sum())))
    return res


def error_banda(cuenta: int, suma_x: int, ancho: int) -> float:
    if cuenta == 0:
        return 0.0
    return (2 * suma_x / cuenta - (ancho - 1)) / (ancho - 1)

