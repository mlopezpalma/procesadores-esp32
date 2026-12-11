"""Utilidades comunes de las figuras del capítulo de voz (provisional 80) (estilo y salida)."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})


def guarda(fig, nombre):
    salida = AQUI / "png" / nombre
    fig.tight_layout()
    fig.savefig(salida, dpi=300)
    print(salida)


def limpia(*ejes):
    for a in ejes:
        a.spines[["top", "right"]].set_visible(False)
