"""Figura 55-sondeo: tiempo de un ciclo de sondeo de un bus Modbus RTU
con N esclavos, una lectura de 2 registros por esclavo.

Transacción = (8 + 9) caracteres de 11 bits + 2 silencios t3,5 + el
tiempo de respuesta del esclavo (hipótesis: 10 ms). Por encima de
19 200 baudios, t3,5 = 1,750 ms (MODBUS over Serial Line V1.02). La
línea gris muestra el ciclo a 19 200 baudios con un esclavo mudo que
consume el plazo de 300 ms de la pasarela 55c. Mismo modelo que
calculos/cap55.py.
"""
import numpy as np
import matplotlib.pyplot as plt

from tiempos import GRIS  # noqa: F401  (estilo común)

T_RESP, PLAZO = 10e-3, 0.300


def transaccion(b):
    tc = 11 / b
    t35 = 1750e-6 if b > 19200 else 3.5 * tc
    return 17 * tc + 2 * t35 + T_RESP


N = np.arange(1, 33)
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for b, est in ((9600, "-"), (19200, "--"), (115200, ":")):
    ax.plot(N, N * transaccion(b) * 1e3, ls=est, color="black", lw=1.1,
            label=f"{b} baudios".replace("115200", "115 200")
            .replace("19200", "19 200"))
ax.plot(N, ((N - 1) * transaccion(19200) + PLAZO) * 1e3, color="0.55",
        lw=1.4, label="19 200 baudios, un esclavo mudo")
ax.set_xlabel("número de esclavos sondeados (N)")
ax.set_ylabel("duración del ciclo (ms)")
ax.set_xlim(1, 32)
ax.set_ylim(0, 1300)
ax.grid(color="0.9", lw=0.5)
ax.legend(fontsize=7, frameon=False, loc="upper left")
for lado in ("right", "top"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig("png/55-sondeo.png", dpi=300)
