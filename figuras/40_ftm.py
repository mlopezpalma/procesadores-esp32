"""Figura 40-ftm: intercambio FTM (802.11mc) entre iniciador y
respondedor. El respondedor envía una trama FTM en t1, que llega en
t2; el iniciador contesta con un ACK en t3, que llega en t4. El tiempo
de ida y vuelta es RTT = (t4 − t1) − (t3 − t2), y la distancia,
d = c·RTT/2. Las marcas de tiempo las toma el hardware de la radio.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.7))
ax.set_xlim(0, 10)
ax.set_ylim(-0.3, 6)
ax.axis("off")
for x, txt in ((2, "Respondedor\n(AP, 40d con BOOT)"),
               (8, "Iniciador\n(estación, 40d)")):
    ax.plot([x, x], [0, 5], color="black", lw=1)
    ax.text(x, 5.5, txt, ha="center", va="center", fontsize=7)
ax.annotate("", xy=(8, 3.3), xytext=(2, 4.3),
            arrowprops=dict(arrowstyle="-|>", lw=0.8))
ax.text(5, 4.05, "trama FTM", ha="center", fontsize=7, rotation=-9)
ax.annotate("", xy=(2, 1.3), xytext=(8, 2.3),
            arrowprops=dict(arrowstyle="-|>", lw=0.8))
ax.text(5, 2.05, "ACK", ha="center", fontsize=7, rotation=9)
for x, y, t in ((2, 4.3, "t1"), (8, 3.3, "t2"), (8, 2.3, "t3"),
                (2, 1.3, "t4")):
    ax.plot(x, y, "o", color="black", ms=3)
    ax.text(x + (0.25 if x > 5 else -0.25), y, t,
            ha="left" if x > 5 else "right", va="center", fontsize=7.5)
ax.text(5, 0.25, "RTT = (t4 − t1) − (t3 − t2);   d = c · RTT / 2;   "
        "1 ns de RTT ≈ 15 cm", ha="center", fontsize=7)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "40-ftm.png"
fig.savefig(salida, dpi=300)
print(salida)
