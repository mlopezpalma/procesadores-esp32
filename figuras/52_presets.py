"""Figura 52-presets: tiempo en el aire de un mensaje de texto con cada preset.

Mensaje de 40 B de protobuf cifrado más los 16 B de cabecera de Meshtastic, con
la fórmula del SX1262 (python/malla/presets.py: preámbulo de 16 símbolos, CRC,
cabecera explícita). A la derecha, la sensibilidad teórica kTB + NF + SNR límite
con NF = 6 dB (hipótesis, el valor más bajo que se deduce de la hoja del SX1276).
LongTurbo y ShortTurbo usan 500 kHz y no caben en los 250 kHz de EU_868.
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from lora.aire import sensibilidad_teorica_dbm  # noqa: E402
from malla.presets import EU_868, PRESETS, canales, tiempo_en_aire  # noqa: E402

from _mensajes import guardar  # noqa: E402

orden = ["ShortTurbo", "ShortFast", "ShortSlow", "MediumFast", "MediumSlow",
         "LongTurbo", "LongFast", "LongModerate", "LongSlow"]
toas = [tiempo_en_aire(p, 40) * 1e3 for p in orden]
fig, ax = plt.subplots(figsize=(4.3, 2.9))
y = range(len(orden))
cabe = [canales(EU_868, p) > 0 for p in orden]
ax.barh(list(y), toas, color=["0.35" if c else "white" for c in cabe], edgecolor="black", lw=0.6)
for i, (p, t) in enumerate(zip(orden, toas)):
    bw, sf, cr = PRESETS[p]
    s = sensibilidad_teorica_dbm(sf, bw * 1e3, 6)
    ax.text(t * 1.12, i, f"{t:.0f} ms · SF{sf}, {bw} kHz, 4/{cr} · {s:.0f} dBm".replace("-", "−"),
            va="center", fontsize=7)
ax.set_yticks(list(y))
ax.set_yticklabels(orden, fontsize=7)
ax.set_xscale("log")
ax.set_xlim(10, 1.5e5)
ax.set_xlabel("tiempo en el aire de un mensaje de 40 B (ms)", fontsize=7)
ax.tick_params(labelsize=7)
ax.invert_yaxis()
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
guardar(fig, "52-presets.png")
