"""Figura 71-categorias: por qué no compilaron los proyectos del
experimento. Arriba, la categoría del primer error que asignó el banco
(simulador/caso021_experimento_ia.py); abajo, la revisión a mano del
capítulo (calculos/cap72_revision.json). Lee los dos JSON: ninguna
cifra se escribe a mano.
"""
import json
from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt

import tiempos

REPO = Path(__file__).resolve().parents[1]
RES = json.loads((REPO.parent / "investigacion" /
                  "experimento-ia-resultados.json").read_text("utf-8"))
REV = json.loads((REPO / "calculos" / "cap72_revision.json")
                 .read_text("utf-8"))

auto = Counter(e["categoria"] for f in RES["resultados"]
               for e in f["entornos"] if not e["ok"])
rev = Counter(v["revisada"] for v in REV["fallos"].values())


def partir(t, ancho=34):
    if "\n" in t or len(t) <= ancho:
        return t
    corte = t.rfind(" ", 0, ancho)
    return t[:corte] + "\n" + t[corte + 1:]


fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 4.6),
                             gridspec_kw={"height_ratios": [5, 7]})
for ax, datos, titulo, gris in (
        (a1, auto, "Clasificación automática (primer error)", "0.75"),
        (a2, rev, "Revisión a mano", "0.35")):
    items = datos.most_common()
    ys = range(len(items))
    ax.barh(list(ys), [v for _, v in items], color=gris,
            edgecolor="black", lw=0.5, height=0.6)
    ax.set_yticks(list(ys))
    ax.set_yticklabels([partir(k) for k, _ in items], fontsize=7)
    ax.invert_yaxis()
    for y, (_, v) in zip(ys, items):
        ax.text(v + 0.08, y, str(v), va="center", fontsize=7)
    ax.set_xlim(0, max(max(auto.values()), max(rev.values())) + 0.8)
    ax.set_xticks(range(0, 7))
    ax.set_title(titulo, fontsize=7.5, loc="left", weight="bold")
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
a2.set_xlabel("proyectos que no compilaron (de 27)")
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/71-categorias.png", dpi=300)
