"""Figura 71-embudo: de los 27 proyectos que generó la IA, cuántos
compilan y cuántos de esos hacen lo que se pedía, según la revisión a
mano (gravedad del peor hallazgo de cada proyecto). Lee
investigacion/experimento-ia-resultados.json y
calculos/cap72_revision.json.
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
ok = [f["id"] for f in RES["resultados"]
      if f["entornos"] and all(e["ok"] for e in f["entornos"])]
orden = {"grave": 3, "media": 2, "leve": 1, None: 0}
peor = {}
for h in REV["hallazgos"]:
    peor[h["id"]] = max(peor.get(h["id"], 0), orden[h["gravedad"]])
c = Counter(peor.values())
tramos = [("no compila", len(RES["resultados"]) - len(ok), "white"),
          ("compila, fallo grave", c[3], "0.25"),
          ("compila, fallo medio", c[2], "0.5"),
          ("compila, fallo leve", c[1], "0.75"),
          ("sin hallazgos", c[0], "0.92")]

fig, ax = plt.subplots(figsize=(4.7, 1.5))
x = 0
for k, (nombre, n, gris) in enumerate(tramos):
    ax.barh(0, n, left=x, color=gris, edgecolor="black", lw=0.6,
            hatch="//" if nombre == "no compila" else None, height=0.5)
    ax.text(x + n / 2, 0, str(n), ha="center", va="center", fontsize=7.5,
            color="white" if gris == "0.25" else "black",
            bbox=dict(fc="white", ec="none", pad=0.6)
            if nombre == "no compila" else None)
    ax.text(x + n / 2, 0.42 if k in (0, 1, 3) else -0.42, nombre,
            ha="center", va="center", fontsize=6.8)
    x += n
ax.set_xlim(0, x)
ax.set_ylim(-0.6, 0.6)
ax.set_yticks([])
ax.set_xticks(range(0, x + 1, 3))
ax.set_xlabel("proyectos del experimento")
for lado in ("top", "right", "left"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/71-embudo.png", dpi=300)
