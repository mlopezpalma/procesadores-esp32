"""FOMO: de la rejilla de probabilidades a los centros de los objetos.

La red no da cajas: da, para cada celda de 8×8 píxeles, la
probabilidad de cada clase. Las celdas vecinas (4-conexas) de la misma
clase por encima del umbral se juntan en un objeto, y su centro es la
media de los centros de sus celdas. Lo mismo hace la placa en
proyectos/68d-fomo-objetos/include/fomo.h.
"""
from __future__ import annotations

import numpy as np

CELDA = 8


def centros(prob, umbral=0.5):
    """prob: (g, g, clases) con la clase 0 = fondo.

    Devuelve [(x, y, clase, p_max)] en píxeles."""
    g = prob.shape[0]
    clase = prob[..., 1:].argmax(-1) + 1
    p = prob[..., 1:].max(-1)
    activa = p >= umbral
    visto = np.zeros_like(activa)
    salida = []
    for i in range(g):
        for j in range(g):
            if not activa[i, j] or visto[i, j]:
                continue
            pila, celdas = [(i, j)], []
            visto[i, j] = True
            while pila:  # relleno por inundación
                a, b = pila.pop()
                celdas.append((a, b))
                for da, db in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    u, v = a + da, b + db
                    if (0 <= u < g and 0 <= v < g and activa[u, v]
                            and not visto[u, v]
                            and clase[u, v] == clase[i, j]):
                        visto[u, v] = True
                        pila.append((u, v))
            ys, xs = np.array(celdas).T
            salida.append(
                ((xs.mean() + 0.5) * CELDA, (ys.mean() + 0.5) * CELDA,
                 int(clase[i, j]), float(p[ys, xs].max())))
    return salida


def emparejar(pred, verdad, distancia=12.0):
    """Cuenta aciertos, falsos positivos y falsos negativos.

    Un acierto es una predicción de la misma clase a menos de
    'distancia' píxeles de un objeto verdadero aún sin pareja."""
    libres = list(verdad)
    vp = fp = 0
    for x, y, c, _ in sorted(pred, key=lambda t: -t[3]):
        mejor, dmin = None, distancia
        for k, (a, b, cv) in enumerate(libres):
            d = np.hypot(x - a, y - b)
            if cv == c and d <= dmin:
                mejor, dmin = k, d
        if mejor is None:
            fp += 1
        else:
            vp += 1
            libres.pop(mejor)
    return vp, fp, len(libres)


def f1(vp, fp, fn):
    precision = vp / max(vp + fp, 1)
    exhaustividad = vp / max(vp + fn, 1)
    media = 2 * precision * exhaustividad
    return precision, exhaustividad, media / max(
        precision + exhaustividad, 1e-12)
