"""Figura 50-qr: los 88 bits del QR de Matter y su paso a base38.

Carga de ejemplo de la documentación de ESP-Matter y de chip-tool:
VID 0xFFF1, PID 0x8000, BLE, discriminador 3840, código 20202021 ->
MT:Y.K9042C00KA0648G00. Campos y anchos: connectedhomeip
src/setup_payload/SetupPayload.h. Los bytes y los trozos los calcula
python/matter/onboarding.py.
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from matter.onboarding import CAMPOS, Carga, base38, empaquetar  # noqa

c = Carga(3840, 20202021, 0xFFF1, 0x8000)
datos = empaquetar(c)
valores = {"version": "0", "vid": "0xFFF1", "pid": "0x8000",
           "flujo": "0", "descubrimiento": "BLE", "discriminador": "3840",
           "codigo": "20202021", "relleno": "0"}
fig, ax = plt.subplots(figsize=(4.7, 2.6))
x = 0
for i, (nombre, nb) in enumerate(CAMPOS):
    g = ("0.6", "0.85")[i % 2]
    ax.add_patch(plt.Rectangle((x, 2), nb, 0.6, facecolor=g,
                               edgecolor="black", lw=0.6))
    corto = {"descubrimiento": "desc.", "discriminador": "discr.",
             "codigo": "código"}.get(nombre, nombre)
    etiqueta = f"{corto}\n{nb} b" if nb >= 8 else f"{nb}"
    ax.text(x + nb / 2, 2.3, etiqueta, ha="center", va="center",
            fontsize=7)
    if nb >= 8:
        ax.text(x + nb / 2, 2.75, valores[nombre], ha="center",
                fontsize=7)
    x += nb
ax.text(0, 3.05, "Bit 0 (menos significativo) a la izquierda: "
        "3 + 16 + 16 + 2 + 8 + 12 + 27 + 4 = 88 bits",
        fontsize=7)
for k in range(4):
    trozo = datos[3 * k:3 * k + 3]
    x0 = 24 * k
    ancho = 8 * len(trozo)
    ax.add_patch(plt.Rectangle((x0, 0.9), ancho, 0.5, facecolor="white",
                               edgecolor="black", lw=0.6))
    ax.text(x0 + ancho / 2, 1.15, trozo.hex(" ").upper(), ha="center",
            va="center", fontsize=7, family="monospace")
    ax.annotate("", xy=(x0 + ancho / 2, 0.55),
                xytext=(x0 + ancho / 2, 0.9),
                arrowprops=dict(arrowstyle="-|>", lw=0.6,
                                color="black"))
    ax.text(x0 + ancho / 2, 0.35, base38(trozo), ha="center",
            va="center", fontsize=8, family="monospace",
            fontweight="bold")
ax.text(0, -0.15, f"11 B en trozos de 3 B (el último de 2 B) → "
        f"5, 5, 5 y 4 símbolos → MT:{base38(datos)}", fontsize=7,
        va="top")
ax.set_xlim(-1, 89)
ax.set_ylim(-0.55, 3.3)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/50-qr.png", dpi=300)
