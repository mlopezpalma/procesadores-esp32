"""Figura 47-binding: flujo del enlace directo (binding) entre el interruptor y la luz.

Es lo que hace el núcleo 3.3.13 (ZigbeeCore.cpp y ZigbeeSwitch.cpp): la luz se
une y anuncia (Device_annce); el interruptor pregunta qué endpoint tiene el
cluster On/Off (Match_Desc_req/rsp) y escribe el enlace en su tabla (Bind_req);
desde entonces, cada pulsación va directa a la luz con su ACK de la MAC.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 3.7))
X_LUZ, X_INT = 0.6, 3.6
for x, nombre in ((X_LUZ, "Bombilla 47b\n(se une)"), (X_INT, "Interruptor 47c\n(coordinador)")):
    ax.text(x, 9.6, nombre, ha="center", va="bottom", fontsize=7.5, weight="bold")
    ax.plot([x, x], [0.2, 9.5], color="black", lw=0.8)
pasos = [
    (X_LUZ, X_INT, 8.9, "Asociación y clave de red (cifrada)", "-"),
    (X_LUZ, X_INT, 8.0, "Device_annce (ZDO, difusión)", "-"),
    (X_INT, X_LUZ, 7.0, "Match_Desc_req: ¿quién tiene On/Off 0x0006?", "-"),
    (X_LUZ, X_INT, 6.1, "Match_Desc_rsp: endpoint 10", "-"),
    (X_INT, X_INT, 4.8, "Bind_req a sí mismo:\nep 5, cluster 0x0006 →\nIEEE de la luz, ep 10;\nel enlace queda\nen su tabla", "self"),
    (X_INT, X_LUZ, 3.1, "Botón: Toggle (0x0006, orden 0x02) por la tabla", "-"),
    (X_LUZ, X_INT, 2.2, "ACK de la MAC + Default Response (ZCL)", "--"),
    (X_LUZ, X_INT, 1.2, "Report Attributes: OnOff = 1 (si se configuró)", "--"),
]
for x1, x2, y, texto, estilo in pasos:
    if estilo == "self":
        ax.text(x1 - 0.1, y, texto, ha="right", va="center", fontsize=7,
                bbox=dict(boxstyle="square,pad=0.3", fc="white", ec="black", lw=0.6))
    else:
        ax.annotate("", xy=(x2, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle="-|>", lw=0.9, color="black", ls=estilo))
        ax.text((x1 + x2) / 2, y + 0.12, texto, ha="center", va="bottom", fontsize=7)
ax.axhspan(3.6, 9.3, xmin=0, xmax=1, color="0.93", zorder=-1)
ax.text(-0.15, 9.15, "una vez,\nal unirse", ha="left", va="top", fontsize=7, style="italic")
ax.text(2.1, 0.35, "cada pulsación, sin pasar por ninguna centralita", ha="center", fontsize=7, style="italic")
ax.set_xlim(-0.2, 4.4)
ax.set_ylim(0, 10.4)
ax.set_axis_off()
fig.tight_layout()
salida = Path(__file__).parent / "png" / "47-binding.png"
fig.savefig(salida, dpi=300)
print(salida)
