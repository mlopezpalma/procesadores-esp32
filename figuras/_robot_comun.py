"""Utilidades comunes de las figuras de los capítulos 29–32: importa el paquete robot."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
PNG = Path(__file__).parent / "png"
PNG.mkdir(exist_ok=True)


def limpiar(ax):
    ax.spines[["top", "right"]].set_visible(False)


def guardar(fig, nombre):
    salida = PNG / nombre
    fig.savefig(salida, dpi=300)
    print(salida)


def comas(*ejes):
    """Números de los ejes con coma decimal."""
    from matplotlib.ticker import FuncFormatter
    f = FuncFormatter(lambda x, _: f"{x:g}".replace(".", ",").replace("-", "−"))
    for ax in ejes:
        ax.xaxis.set_major_formatter(f)
        ax.yaxis.set_major_formatter(f)


def num(x, dec=2):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")
