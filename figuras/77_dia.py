"""Figura 76 — Un día de un nodo: despertares anómalos y lo que se envía.

Día simulado con registrador.simulado (nodo 3, máquina mal entre los ciclos 300 y 420, un 10 %
de ACK perdidos): arriba, cada despertar anómalo; abajo, los envíos por clase. Salida:
png/76-dia.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from registrador.decision import EstadoNodo, confirmar, despertar  # noqa: E402
from registrador.evento import CLASES  # noqa: E402
from registrador.simulado import medida  # noqa: E402

rng = np.random.default_rng(76)
e = EstadoNodo()
fuera, envios = [], []
for ciclo in range(24 * 60):
    m = medida(300 <= ciclo < 420, rng)
    if m.fuera_espectro >= 2 or m.fuera_nivel >= 2:
        fuera.append(ciclo)
    if despertar(e, m):
        ack = rng.random() > 0.1
        envios.append((ciclo, CLASES[e.ev.clase], ack))
        confirmar(e, ack)

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 1.9))
h = np.array(fuera) / 60
ax.plot(h, np.full(len(h), 1.0), "|", color="0.5", ms=6)
y = {"latido": 0.0, "anomalia": -0.5, "normal": -0.5}
for c, cl, ack in envios:
    ax.plot([c / 60], [y[cl]], "o" if cl == "anomalia" else ("s" if cl == "normal" else "^"),
            color="0" if ack else "0.6", ms=4, mfc="0" if ack else "1")
ax.set_yticks([1, 0, -0.5])
ax.set_yticklabels(["despertar anómalo", "latido", "anomalía / normal"])
ax.set_xlabel("hora del día")
ax.set_xlim(0, 24)
ax.set_ylim(-0.9, 1.4)
ax.text(5.2, -0.82, "● anomalía   ■ normal   ○ sin ACK (se reenvía)", fontsize=7)
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "77-dia.png", dpi=300)
print("png/76-dia.png")
print(len(envios), "envíos", sum(1 for x in envios if not x[2]), "sin ACK")
