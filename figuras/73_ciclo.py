"""Figura 72 — Un despertar de la estación 73a en el tiempo (esquema con las corrientes supuestas de cap73.py).

Arriba, el ESP32-C3: arranque y sensores, WiFi y MQTT, refresco del panel con la CPU esperando, y
deep sleep. Abajo, lo que pasa a la vez fuera del chip: el BH1750 mide mientras la WiFi conecta y el
SCD41 hace su disparo único de 5 s con el ESP32 ya dormido. Escala de corriente logarítmica.
Salida: png/72-ciclo.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import importlib.util
import sys

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
spec = importlib.util.spec_from_file_location("cap72", AQUI.parent / "calculos" / "cap73.py")
cap72 = importlib.util.module_from_spec(spec)
_salida = sys.stdout
sys.stdout = open("/dev/null", "w")
spec.loader.exec_module(cap72)
sys.stdout = _salida
c = cap72.ciclo()
T_ARR, T_WIFI, T_REF = (f.segundos for f in c.fases)
I_SUENO = (sum(c.sueno_ua.values()) + c.continuas_ua["divisor"]) / 1000   # mA, sin el SCD41
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(4.7, 2.9), sharex=True,
                             gridspec_kw={"height_ratios": [2.2, 1]})
t = [0, 0, T_ARR, T_ARR, T_ARR + T_WIFI, T_ARR + T_WIFI, T_ARR + T_WIFI + T_REF,
     T_ARR + T_WIFI + T_REF, 8]
i = [I_SUENO, 30, 30, 100, 100, 33, 33, I_SUENO, I_SUENO]   # mA
a1.step(t, i, where="post", color="0.1", lw=1.2)
a1.set_yscale("log")
a1.set_ylim(0.01, 300)
a1.set_ylabel("corriente (mA)")
a1.annotate("arranque", (T_ARR / 2, 30), (0.05, 4), fontsize=7,
            arrowprops={"arrowstyle": "-", "color": "0.4", "lw": 0.6})
a1.text(T_ARR, 140, "WiFi y MQTT", ha="left", fontsize=7)
a1.text(T_ARR + T_WIFI + T_REF / 2, 45, "panel", ha="center", fontsize=7)
a1.text(4.5, 0.05, f"deep sleep (≈ {I_SUENO * 1000:.0f} µA sin el SCD41)", ha="center", fontsize=7)
a1.spines[["top", "right"]].set_visible(False)
filas = [("BH1750", 0.05, 0.054, "0.4"), ("SCD41", T_ARR + T_WIFI, 5.0, "0.65")]
for k, (nom, x, w, g) in enumerate(filas):
    a2.broken_barh([(x, w)], (k - 0.3, 0.6), color=g)
    a2.text(x + w + 0.1, k, "mide 54 ms" if nom == "BH1750" else "disparo único de 5 s", va="center",
            fontsize=7)
a2.set_yticks([0, 1])
a2.set_yticklabels([f[0] for f in filas])
a2.set_ylim(-0.6, 1.6)
a2.set_xlabel("tiempo desde que despierta (s)")
a2.set_xlim(0, 8)
a2.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "73-ciclo.png", dpi=300)
print("png/72-ciclo.png")
