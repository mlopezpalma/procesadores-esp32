"""Figura 14-pdm: PDM frente a PCM.

Arriba, un seno (señal analógica) y las muestras PCM que salen del
filtro CIC (orden 4, diezmado 64). Abajo, los bits PDM de un trozo:
donde la señal es alta hay más unos. Datos de decodificadores/i2s.py.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from decodificadores.i2s import cic_decimar, modulador_pdm, senoidal  # noqa

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "axes.linewidth": 0.6})
OSR, FS_PCM, F = 64, 16000, 1000
FS_PDM = OSR * FS_PCM
x = senoidal(F, FS_PDM, OSR * 160, 0.6)
bits = modulador_pdm(x)
pcm = cic_decimar(bits, OSR, 4)
# la muestra k sale en la entrada (k + 5)·64 - 1 (se quitaron 4 de
# arranque) y el CIC retrasa N(R-1)/2 = 126 entradas: unas 2 salidas
retardo = 3
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.0),
                             gridspec_kw={"height_ratios": [2, 1]})
t_ms = [k / FS_PDM * 1e3 for k in range(len(x))]
a1.plot(t_ms, x, color="0.6", lw=0.8, label="señal")
tp = [(k + retardo) / FS_PCM * 1e3 for k in range(len(pcm))]
a1.plot(tp, pcm, "o", color="black", ms=2.5, label="PCM tras el CIC (16 kHz)")
a1.set_xlim(1, 3)
a1.set_ylabel("amplitud")
a1.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2,
          fontsize=7, frameon=False)
k0 = int(1.2e-3 * FS_PDM)
trozo = bits[k0:k0 + 128]
a2.step([(k0 + k) / FS_PDM * 1e3 for k in range(128)], trozo, where="post",
        color="black", lw=0.6)
a2.set_ylim(-0.2, 1.2)
a2.set_yticks([0, 1])
a2.set_xlabel("tiempo (ms)")
a2.set_ylabel("PDM")
a2.set_title("128 bits PDM a 1,024 MHz (125 µs)", fontsize=7)
coma = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
for a in (a1, a2):
    a.xaxis.set_major_formatter(coma)
    a.yaxis.set_major_formatter(coma)
    for lado in ("right", "top"):
        a.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig(Path(__file__).parent / "png" / "14-pdm.png", dpi=300)
