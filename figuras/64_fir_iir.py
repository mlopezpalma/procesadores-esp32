"""Figura 64 — El mismo paso bajo (fs = 16 kHz; paso hasta 3 kHz con
0,1 dB; rechazo desde 4 kHz con 60 dB) como FIR de Parks-McClellan y
como IIR elíptico: módulo, fase y retardo de grupo. El FIR
tiene retardo constante; el IIR, mucho menor de media pero variable
cerca del corte. Diseños de repo/python/dsp. Salida: png/64-fir-iir.png.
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
FS = 16000
n, h = diseno.minimo_remez(3000, 4000, FS, 0.1, 60)
ne = signal.ellipord(3000, 4000, 0.1, 60, fs=FS)[0]
sos = signal.ellip(ne, 0.1, 60, 3000, fs=FS, output="sos")
f = np.linspace(5, FS / 2 - 5, 3000)
_, Hf = signal.freqz(h, worN=f, fs=FS)
_, Hi = signal.sosfreqz(sos, worN=f, fs=FS)
_, gf = signal.group_delay((h, [1]), w=f, fs=FS)
_, gi = signal.group_delay(signal.sos2tf(sos), w=f, fs=FS)
fig, (a1, a3, a2) = plt.subplots(3, 1, figsize=(4.7, 4.6),
                                 sharex=True)
a1.plot(f / 1000, 20 * np.log10(np.abs(Hf)), color="black", lw=1,
        label=f"FIR remez, {n} coef.")
a1.plot(f / 1000, 20 * np.log10(np.abs(Hi)), color="black", lw=1,
        ls="--", label=f"IIR elíptico, orden {ne}")
a1.set_ylim(-90, 5)
a1.set_ylabel("Módulo (dB)")
a1.axhline(-60, color="0.6", lw=0.6)
a1.axvspan(3, 4, color="0.9", lw=0)
a1.legend(fontsize=7, frameon=False)
a3.plot(f / 1000, np.degrees(np.unwrap(np.angle(Hf))), color="black",
        lw=1)
a3.plot(f / 1000, np.degrees(np.unwrap(np.angle(Hi))), color="black",
        lw=1, ls="--")
a3.set_ylim(-2500, 200)
a3.set_ylabel("Fase (grados)")
a3.axvspan(3, 4, color="0.9", lw=0)
a2.plot(f / 1000, gf, color="black", lw=1)
a2.plot(f / 1000, gi, color="black", lw=1, ls="--")
a2.axvspan(3, 4, color="0.9", lw=0)
a2.set_ylim(0, 60)
a2.set_xlim(0, 4.5)
a2.set_ylabel("Retardo de grupo\n(muestras)")
a2.set_xlabel("Frecuencia (kHz); en gris, la banda de transición")
for a in (a1, a2, a3):
    a.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
salida = Path(__file__).parent / "png" / "64-fir-iir.png"
fig.savefig(salida, dpi=300)
print(salida)
