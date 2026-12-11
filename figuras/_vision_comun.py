"""Ayuda de las figuras del capítulo 67: estilo y acceso a vision/."""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from vision import algoritmos as A, pgm  # noqa: E402,F401

IMAGENES = AQUI.parent / "python" / "vision" / "imagenes"
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "savefig.dpi": 300})


def leer(nombre: str):
    return pgm.leer(IMAGENES / nombre)


def imagen(ax, img, titulo: str) -> None:
    ax.imshow(img, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
    ax.set_title(titulo, fontsize=7.5)
    ax.set_xticks([])
    ax.set_yticks([])
