"""Figura 66-formatos: cómo viajan y se guardan los píxeles.

RGB565: 16 bits por píxel, byte alto primero (5 de rojo, 6 de verde,
5 de azul). YUV422: dos píxeles en 4 bytes (Y0 U Y1 V). Escala de
grises: solo Y, 1 byte (el OV2640 la envía como YUV y el ESP32 se
queda con las Y: ll_cam.c de esp32-camera). JPEG: bloques de 8 x 8
comprimidos, de longitud variable.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "savefig.dpi": 300})
GRIS = {"R": "0.45", "G": "0.7", "B": "0.9", "Y": "0.8", "U": "0.6",
        "V": "0.6", "J": "0.85"}

fig, ax = plt.subplots(figsize=(4.7, 2.9))


def caja(x, y, w, texto, color="white", h=0.42, fs=7):
    ax.add_patch(plt.Rectangle((x, y), w, h, fc=color, ec="black",
                               lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=fs, color="white" if color == "0.45" else "black")


# RGB565: 16 bits
y = 3.2
ax.text(-0.15, y + 0.21, "RGB565", ha="right", va="center",
        fontweight="bold")
bits = ["R4", "R3", "R2", "R1", "R0", "G5", "G4", "G3",
        "G2", "G1", "G0", "B4", "B3", "B2", "B1", "B0"]
for i, b in enumerate(bits):
    caja(i * 0.5, y, 0.5, b, GRIS[b[0]], fs=7)
ax.text(2.0, y + 0.5, "byte alto (1.º)", ha="center", va="bottom",
        fontsize=7)
ax.text(6.0, y + 0.5, "byte bajo (2.º)", ha="center", va="bottom",
        fontsize=7)
ax.plot([4, 4], [y - 0.05, y + 0.47], color="black", lw=1.6)

# YUV422
y = 2.2
ax.text(-0.15, y + 0.21, "YUV422", ha="right", va="center",
        fontweight="bold")
for i, b in enumerate(["Y0", "U0", "Y1", "V0", "Y2", "U2", "Y3", "V2"]):
    caja(i * 1.0, y, 1.0, b, GRIS[b[0]])
ax.text(4.0, y - 0.08, "2 bytes por píxel: cada pareja de píxeles "
        "comparte U y V", ha="center", va="top", fontsize=7)

# Escala de grises
y = 1.05
ax.text(-0.15, y + 0.21, "Grises", ha="right", va="center",
        fontweight="bold")
for i in range(8):
    caja(i * 1.0, y, 1.0, f"Y{i}", GRIS["Y"])
ax.text(4.0, y - 0.08, "1 byte por píxel en memoria (el OV2640 envía "
        "YUV: 2 bytes por píxel en el bus)", ha="center", va="top",
        fontsize=7)

# JPEG
y = -0.05
ax.text(-0.15, y + 0.21, "JPEG", ha="right", va="center",
        fontweight="bold")
caja(0, y, 0.9, "SOI\nFFD8", "white", fs=7)
caja(0.9, y, 1.5, "cabeceras\n(tablas)", "0.9", fs=7)
for i, w in enumerate([0.9, 0.6, 1.1, 0.5, 0.8]):
    x0 = 2.4 + sum([0.9, 0.6, 1.1, 0.5, 0.8][:i])
    caja(x0, y, w, f"8×8\n#{i}", GRIS["J"], fs=7)
caja(2.4 + 3.9, y, 0.8, "…", "white")
caja(7.1, y, 0.9, "EOI\nFFD9", "white", fs=7)
ax.text(4.0, y - 0.08, "longitud variable: depende de la escena "
        "y de jpeg_quality", ha="center", va="top", fontsize=7)

ax.set_xlim(-1.4, 8.1)
ax.set_ylim(-0.6, 3.95)
ax.axis("off")
fig.tight_layout()
fig.savefig("png/66-formatos.png")
