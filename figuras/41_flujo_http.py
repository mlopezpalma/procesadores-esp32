"""Figura 41-flujo-http: lo que pasa en la red durante un GET por
HTTPS (proyecto 41a). Cada flecha diagonal es un viaje por la red; el
tiempo crece hacia abajo. DNS (1 ida y vuelta), conexión TCP (1),
negociación TLS 1.2 (2; TLS 1.3 ahorra 1) y petición/respuesta (1).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 4.4))
ax.set_xlim(0, 10)
ax.set_ylim(-0.5, 13.6)
ax.axis("off")
X1, X2 = 2.2, 7.8
for x, t in ((X1, "ESP32\n(cliente)"), (X2, "servidor\napi.open-meteo.com")):
    ax.plot([x, x], [0.5, 12.5], color="black", lw=1)
    ax.text(x, 13.1, t, ha="center", va="center", fontsize=7)
y = 12.2
mensajes = [
    ("→", "DNS: ¿IP de api.open-meteo.com?", "DNS"),
    ("←", "IP", None),
    ("→", "SYN", "TCP"),
    ("←", "SYN-ACK", None),
    ("→", "ACK + ClientHello", "TLS"),
    ("←", "ServerHello, certificados", None),
    ("→", "clave, Finished", None),
    ("←", "Finished", None),
    ("→", "GET /v1/forecast… (cifrado)", "HTTP"),
    ("←", "200 OK + JSON (cifrado)", None),
]
for sentido, texto, fase in mensajes:
    a, b = (X1, X2) if sentido == "→" else (X2, X1)
    ax.annotate("", xy=(b, y - 0.9), xytext=(a, y),
                arrowprops=dict(arrowstyle="-|>", lw=0.8,
                                color="black"))
    ax.text(5, y - 0.3, texto, ha="center", va="bottom", fontsize=6.8,
            bbox=dict(fc="white", ec="none", pad=0.5))
    if fase:
        ax.text(0.2, y - 0.9, fase, ha="left", va="center", fontsize=7,
                weight="bold")
    y -= 1.15
ax.text(5, -0.2, "El DNS va a otro servidor; aquí se dibuja junto para "
        "contar los viajes", ha="center", fontsize=6.8, color="0.3")
fig.tight_layout()
salida = Path(__file__).parent / "png" / "41-flujo-http.png"
fig.savefig(salida, dpi=300)
print(salida)
