"""Utilidades comunes de las figuras del capítulo 26: importa el modelo del motor y el PID."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
PNG = Path(__file__).parent / "png"
GRISES = ("black", "0.45", "0.65", "0.8")
ESTILOS = ("-", "--", "-.", ":")


def limpiar(ax):
    ax.spines[["top", "right"]].set_visible(False)
