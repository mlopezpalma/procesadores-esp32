"""Figura 64 — Respuesta al impulso (arriba) y al escalón (abajo) del
FIR de Parks-McClellan de 47 coeficientes y del Butterworth de orden 4
del proyecto 64a (fs = 16 kHz, corte 3–3,5 kHz). El FIR es simétrico
y su escalón tiene el mismo rizado antes y después del salto; el IIR
responde antes pero oscila solo después. Cálculo con scipy, igual al
que imprime la placa con la orden «i» y «e». Salida:
png/64-impulso-escalon.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "python"))
from dsp import diseno  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
_, h = diseno.minimo_remez(3000, 4000, 16000, 0.1, 60)
sos = diseno.iir_sos("butter", 4, 3500, 16000)
n = np.arange(64)
imp = (n == 0).astype(float)
hf = signal.lfilter(h, [1], imp)
hi = signal.sosfilt(sos, imp)
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.3), sharex=True)
ml, _, _ = a1.stem(n, hf, linefmt="0.5", markerfmt="o", basefmt=" ",
                   label="FIR remez (47)")
ml.set_markersize(2.5)
ml.set_color("0.5")
a1.plot(n, hi, "s-", color="black", ms=2.5, lw=0.8,
        label="Butterworth 4")
a1.set_ylabel("h[n]")
a1.legend(fontsize=7, frameon=False)
a2.plot(n, np.cumsum(hf), "o-", color="0.5", ms=2.5, lw=0.8)
a2.plot(n, np.cumsum(hi), "s-", color="black", ms=2.5, lw=0.8)
a2.axvline(23, color="0.7", lw=0.6, ls=":")
a2.text(24, 0.3, "retardo (N − 1)/2 = 23", fontsize=7)
a2.set_ylabel("Escalón")
a2.set_xlabel("Muestra n (1/16 000 s)")
for a in (a1, a2):
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "64-impulso-escalon.png"
fig.savefig(salida, dpi=300)
print(salida)
