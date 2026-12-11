"""Figura 40-caudal: del caudal de la capa física al de TCP.

Barras: tasa física de 802.11n MCS7 HT20 con intervalo de guarda
corto (72,2 Mbit/s); modelo MAC del capítulo sin agregar tramas y con
A-MPDU de 16; límite de la ventana TCP de 5760 B con RTT de 5 ms; y
medidas de Espressif con iperf (ESP-IDF v5.5, ESP32, TCP RX) en caja
apantallada y en el aire del laboratorio. Los valores del modelo los
calcula repo/calculos/cap40.py.
"""
import json
import subprocess
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
calc = json.loads(subprocess.run(
    [sys.executable, "-I", str(AQUI.parent / "calculos" / "cap40.py")],
    capture_output=True, text=True, check=True).stdout)


def num(clave):
    return float(calc[clave].split()[1].replace(",", "."))


plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
barras = [("física\nMCS7 SGI", 72.2, "white"),
          ("MAC sin\nagregar", num("mac_ht_sin"), "white"),
          ("MAC\nA-MPDU 16", num("mac_ht_ampdu16"), "white"),
          ("ventana TCP\nRTT 5 ms", num("ventana_rtt5"), "0.85"),
          ("Espressif\ncaja", 65, "0.55"),
          ("Espressif\naire", 20, "0.55")]
fig, ax = plt.subplots(figsize=(4.7, 2.5))
for i, (txt, v, c) in enumerate(barras):
    ax.bar(i, v, 0.6, color=c, ec="black", lw=0.8)
    ax.text(i, v + 1.5, f"{v:.1f}".replace(".", ","), ha="center",
            fontsize=7)
ax.set_xticks(range(len(barras)), [b[0] for b in barras], fontsize=7)
ax.set_ylabel("Mbit/s")
ax.set_ylim(0, 82)
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
salida = AQUI / "png" / "40-caudal.png"
fig.savefig(salida, dpi=300)
print(salida)
