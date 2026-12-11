"""Figura 80 — Detector de voz con suelo de ruido: energía de cada
bloque de 16 ms (voz sintética con ruido blanco a 10 dB de SNR), el
suelo que sigue al ruido, el umbral (suelo + 6 dB) y la decisión,
debajo, frente a la verdad. Salida: png/80-vad.png.
"""
import numpy as np

from _f80 import guarda, limpia, plt
from voz import senales as S, vad as V

s, m = S.voz_sintetica(5.0)
x, _ = S.mezclar(s, S.ruido_blanco(len(s), semilla=14), 10)
v = V.VadSuelo()
e, suelo, dec = [], [], []
for i in range(0, len(x) - 255, 256):
    dec.append(v.bloque(x[i:i + 256]))
    e.append(v.energia)
    suelo.append(v.suelo)
t = np.arange(len(e)) * 256 / 16000
real = m[:len(e) * 256].reshape(-1, 256).mean(1) > 0.5
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 3.3), sharex=True,
                             gridspec_kw={"height_ratios": [2.4, 1]})
a1.plot(t, e, color="0.55", lw=0.8, label="energía del bloque")
a1.plot(t, suelo, color="black", lw=1.0, label="suelo de ruido")
a1.plot(t, np.array(suelo) + 6, color="black", lw=0.8, ls="--",
        label="umbral (suelo + 6 dB)")
a1.set_ylabel("dB")
a1.legend(fontsize=7, frameon=False, loc="lower center", ncol=3,
           bbox_to_anchor=(0.5, 1.0))
a2.step(t, np.array(dec) + 0.0, color="black", lw=1.0, where="post",
        label="decisión")
a2.step(t, real * 0.8 + 0.1, color="0.6", lw=1.0, where="post",
        label="verdad")
a2.set_yticks([0, 1], ["ruido", "voz"])
a2.set_xlabel("Tiempo (s)")
a2.set_ylim(-0.1, 1.6)
a2.legend(fontsize=7, frameon=False, loc="upper right", ncol=2)
limpia(a1, a2)
guarda(fig, "70-vad.png")
