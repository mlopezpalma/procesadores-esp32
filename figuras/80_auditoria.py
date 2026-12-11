"""Figura 79.x — Lo que encuentra la auditoría automática (python/seguridad/auditar.py) en los proyectos del libro.

Cuenta los proyectos que usan la red, los que usan TLS y OTA, y los que fallan cada comprobación S1–S4 o dan el
aviso S5. Se recalcula cada vez que se monta el libro. Salida: png/79-auditoria.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from seguridad import auditar as A  # noqa: E402

s = A.resumen(A.auditar())
etiquetas = ["Con red", "Con TLS", "Con OTA", "S1 secretos.h", "S2 clave en\nel código", "S3 setInsecure",
             "S4 OTA sin\nclave ni firma", "S5 MQTT 1883\n(aviso)"]
valores = [s["con_red"], s["con_tls"], s["con_ota"], s["S1"], s["S2"], s["S3"], s["S4"], s["S5"]]
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.7))
y = range(len(valores))[::-1]
ax.barh(list(y), valores, color=["0.55"] * 3 + ["0.25"] * 4 + ["0.8"], edgecolor="black", lw=0.6)
ax.set_yticks(list(y), etiquetas)
for yy, v in zip(y, valores):
    ax.text(v + 0.8, yy, str(v), va="center")
ax.set_xlabel(f"proyectos (de {s['proyectos']} del repositorio)")
ax.spines[["top", "right"]].set_visible(False)
ax.set_xlim(0, max(valores) * 1.15 + 2)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "80-auditoria.png"
fig.savefig(salida, dpi=300)
print(salida)
