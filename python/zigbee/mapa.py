"""Mapa de una red Zigbee a partir de la salida serie del coordinador 48a (capítulo 48).

El 48a escribe una línea por enlace:  ENLACE;<origen>;<vecino>;<tipo>;<LQI>[;<RSSI>]
Este módulo las lee, junta los dos sentidos de cada enlace (cada nodo mide
el LQI con que oye al otro) y escribe el grafo en formato DOT de Graphviz o
lo dibuja con matplotlib.

Uso:  python -m zigbee.mapa captura.txt [mapa.png]
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

LINEA = re.compile(r"ENLACE;(0x[0-9a-fA-F]{4});(0x[0-9a-fA-F]{4});(\w+);(\d+)(?:;(-?\d+))?")


@dataclass
class Mapa:
    tipos: dict[str, str] = field(default_factory=lambda: {"0x0000": "coordinador"})
    lqi: dict[tuple[str, str], int] = field(default_factory=dict)   # (quien mide, a quién oye) → LQI

    def enlaces(self) -> dict[tuple[str, str], tuple[int | None, int | None]]:
        """Pares sin orden con el LQI medido en cada extremo."""
        res = {}
        for (a, b), q in self.lqi.items():
            par = tuple(sorted((a, b)))
            ida, vuelta = res.get(par, (None, None))
            if (a, b) == par:
                ida = q
            else:
                vuelta = q
            res[par] = (ida, vuelta)
        return res

    def peor_enlace(self) -> tuple[tuple[str, str], int]:
        """El enlace cuyo peor sentido tiene el LQI más bajo."""
        return min(((p, min(v for v in q if v is not None)) for p, q in self.enlaces().items()),
                   key=lambda x: x[1])


def leer(texto: str) -> Mapa:
    m = Mapa()
    for linea in texto.splitlines():
        r = LINEA.search(linea)
        if not r:
            continue
        origen, vecino, tipo, lqi = r.group(1).lower(), r.group(2).lower(), r.group(3), int(r.group(4))
        m.tipos.setdefault(vecino, tipo)
        m.lqi[(origen, vecino)] = lqi
    return m


def a_dot(m: Mapa) -> str:
    forma = {"coordinador": "doublecircle", "router": "circle", "final": "box"}
    filas = ["graph zigbee {"]
    for n, t in sorted(m.tipos.items()):
        filas.append(f'  "{n}" [shape={forma.get(t, "ellipse")}];')
    for (a, b), (q1, q2) in sorted(m.enlaces().items()):
        etiqueta = "/".join("?" if q is None else str(q) for q in (q1, q2))
        filas.append(f'  "{a}" -- "{b}" [label="{etiqueta}"];')
    filas.append("}")
    return "\n".join(filas)


def dibujar(m: Mapa, salida: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nodos = sorted(m.tipos)
    pos = {"0x0000": (0.0, 0.0)}
    resto = [n for n in nodos if n != "0x0000"]
    for i, n in enumerate(resto):
        ang = 2 * math.pi * i / max(len(resto), 1)
        r = 1.0 if m.tipos[n] == "router" else 1.8
        pos[n] = (r * math.cos(ang), r * math.sin(ang))
    fig, ax = plt.subplots(figsize=(4.7, 4.0), dpi=300)
    for (a, b), (q1, q2) in m.enlaces().items():
        q = min(v for v in (q1, q2) if v is not None)
        ax.plot(*zip(pos[a], pos[b]), color="black", lw=0.5 + 2.5 * q / 255)
        xm, ym = (pos[a][0] + pos[b][0]) / 2, (pos[a][1] + pos[b][1]) / 2
        ax.text(xm, ym, str(q), fontsize=7, ha="center", va="center", backgroundcolor="white")
    estilo = {"coordinador": ("s", "black"), "router": ("o", "0.5"), "final": ("^", "white")}
    for n in nodos:
        mk, col = estilo.get(m.tipos[n], ("o", "white"))
        ax.plot(*pos[n], marker=mk, ms=12, mfc=col, mec="black")
        ax.text(pos[n][0], pos[n][1] - 0.28, n, fontsize=7, ha="center")
    ax.set_axis_off()
    ax.set_aspect("equal")
    fig.savefig(salida, bbox_inches="tight")


if __name__ == "__main__":
    import sys
    from pathlib import Path
    mapa = leer(Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace"))
    print(a_dot(mapa))
    if len(sys.argv) > 2:
        dibujar(mapa, sys.argv[2])
