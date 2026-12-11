"""Figura 70-coste: coste mensual de cada proyecto del capítulo 71 con
Sonnet 5.5 y con Haiku 5.5. Precios de python/llm/precios.py (página
de precios de Anthropic, 2026-12-03) y tokens de los escenarios de
calculos/_escenarios70.py (hipótesis, no medidas). Escala logarítmica:
Haiku cuesta 20 veces menos por token.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt

import tiempos

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "python"), str(REPO / "calculos")]
from _escenarios70 import ESCENARIOS, NOMBRES  # noqa: E402
from llm import precios  # noqa: E402

fig, ax = plt.subplots(figsize=(4.7, 2.4))
nombres = list(ESCENARIOS)
y = range(len(nombres))
for k, (mod, gris, etq) in enumerate((
        ("claude-sonnet-5-5", "0.3", "Sonnet 5.5"),
        ("claude-haiku-5-5", "0.75", "Haiku 5.5"))):
    vals = [precios.coste_mensual(mod, *ESCENARIOS[n]) for n in nombres]
    ys = [i + (0.2 if k == 0 else -0.2) for i in y]
    ax.barh(ys, vals, height=0.38, color=gris, edgecolor="black",
            lw=0.5, label=etq)
    for yy, v in zip(ys, vals):
        ax.text(v * 1.08, yy, f"{v:.2f} $".replace(".", ","),
                va="center", fontsize=7)
ax.set_xscale("log")
ax.set_xlim(0.01, 60)
ax.set_yticks(list(y))
ax.set_yticklabels([NOMBRES[n] + "\n" + f"{ESCENARIOS[n][2]}/día"
                    for n in nombres])
ax.invert_yaxis()
ax.set_xlabel("dólares al mes (escala logarítmica)")
ax.legend(loc="lower right", frameon=False)
for lado in ("top", "right"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/70-coste.png", dpi=300)
