"""Figura 76 — Tres formas de mandar la vibración: en bruto, bandas en cada despertar y solo eventos.

Bytes al día, tiempo de canal ocupado al día y autonomía con 1000 mAh al 80 %, en escala
logarítmica, de registrador.presupuesto.estrategias con las hipótesis de calculos/cap77.py.
Salida: png/76-estrategias.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from registrador.presupuesto import estrategias  # noqa: E402

SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def texto(v):
    """1,7·10⁸ para los grandes; dos cifras significativas y coma decimal."""
    if v >= 1e4:
        e = len(str(int(v))) - 1
        return f"{v / 10 ** e:.1f}".replace(".", ",") + "·10" + str(e).translate(SUP)
    if v >= 100:
        return f"{v:.0f}"
    return f"{v:.2g}".replace(".", ",")


est = estrategias()
nombres = [e.nombre for e in est]
grises = ["0.25", "0.55", "0.8"]
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(1, 3, figsize=(4.7, 2.0))
for a, val, tit in ((ax[0], [e.bytes_dia for e in est], "bytes al día"),
                    (ax[1], [e.aire_s_dia for e in est], "canal ocupado (s/día)"),
                    (ax[2], [e.autonomia_dias for e in est], "autonomía (días)")):
    barras = a.bar(range(3), val, color=grises, edgecolor="0", lw=0.6)
    a.set_yscale("log")
    a.set_title(tit, fontsize=7.5)
    a.set_xticks(range(3))
    a.set_xticklabels(nombres, rotation=30, fontsize=7)
    a.spines[["top", "right"]].set_visible(False)
    for b, v in zip(barras, val):
        txt = texto(v)
        a.text(b.get_x() + b.get_width() / 2, v * 1.3, txt, ha="center", fontsize=7)
    a.set_ylim(min(val) / 3, max(val) * 8)
fig.tight_layout()
fig.savefig(AQUI / "png" / "77-estrategias.png", dpi=300)
print("png/76-estrategias.png")
