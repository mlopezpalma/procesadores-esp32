"""Figura 50-puesta: la puesta en marcha (commissioning) de Matter.

Pasos de Matter Core Specification 1.2, capítulo 5 (Commissioning):
descubrimiento por BLE con el discriminador, PASE (SPAKE2+ con el
código de acceso), armado del fail-safe, atestación (DAC -> PAI ->
PAA y Certification Declaration), CSR y NOC del fabric,
credenciales de la red (WiFi o dataset de Thread), conexión,
descubrimiento operativo por DNS-SD, CASE y CommissioningComplete.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

AQUI = Path(__file__).resolve().parent
pasos = [  # (texto, sentido: 1 = controlador -> nodo, -1 = al revés)
    ("Anuncio BLE con discriminador, VID y PID", -1, "BLE"),
    ("PASE: SPAKE2+ con el código de acceso", 1, "BLE"),
    ("Arma el fail-safe (deshace todo si falla)", 1, "BLE"),
    ("Atestación: DAC + PAI y Certification Declaration", -1, "BLE"),
    ("CSR del nodo -> NOC firmado por la CA del fabric", 1, "BLE"),
    ("Credenciales de red: SSID y clave, o dataset Thread", 1, "BLE"),
    ("ConnectNetwork: el nodo se une a WiFi o a Thread", 1, "BLE"),
    ("Anuncio operativo por DNS-SD (_matter._tcp)", -1, "IPv6"),
    ("CASE: sesión cifrada con los certificados NOC", 1, "IPv6"),
    ("CommissioningComplete: se desarma el fail-safe", 1, "IPv6"),
]
fig, ax = plt.subplots(figsize=(4.7, 3.5))
xc, xn = 0.08, 0.92
n = len(pasos)
for x, t in ((xc, "Controlador\n(móvil, HA,\nchip-tool)"),
             (xn, "Nodo\nESP32")):
    ax.add_patch(plt.Rectangle((x - 0.1, n + 0.2), 0.2, 1.1,
                               facecolor="0.85", edgecolor="black",
                               lw=0.6))
    ax.text(x, n + 0.75, t, ha="center", va="center", fontsize=7)
    ax.plot([x, x], [0.2, n + 0.2], color="black", lw=0.8)
for i, (texto, s, via) in enumerate(pasos):
    y = n - i - 0.2
    a, b = (xc, xn) if s > 0 else (xn, xc)
    estilo = "-" if via == "BLE" else "--"
    ax.annotate("", xy=(b, y), xytext=(a, y),
                arrowprops=dict(arrowstyle="-|>", lw=0.7, ls=estilo,
                                color="black"))
    ax.text(0.5, y + 0.12, f"{i + 1}. {texto}", ha="center",
            va="bottom", fontsize=7)
ax.text(0.5, -0.1, "Línea continua: por BLE (CHIPoBLE). "
        "Discontinua: por IPv6, ya en WiFi o Thread.", ha="center",
        fontsize=7, color="0.3")
ax.set_xlim(-0.02, 1.02)
ax.set_ylim(-0.3, n + 1.4)
ax.axis("off")
fig.tight_layout()
fig.savefig(AQUI / "png/50-puesta.png", dpi=300)
