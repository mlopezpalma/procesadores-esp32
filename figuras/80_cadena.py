"""Figura 79.x — La cadena de confianza del arranque seguro v2 y dónde entran el cifrado de flash y la OTA firmada.

La ROM del chip (no se puede cambiar) comprueba la firma del cargador con la clave pública cuyo resumen está en eFuse;
el cargador comprueba la de la aplicación y, en cada OTA, la de la imagen nueva; la aplicación del proyecto 80b
comprueba además una firma propia antes de marcar la ranura. Debajo, la flash cifrada con XTS-AES y su clave en
eFuse. Datos: guías «Secure Boot v2» y «Flash Encryption» de ESP-IDF 5.5. Salida: png/79-cadena.png.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({"font.size": 7, "font.family": "DejaVu Sans"})
fig = plt.figure(figsize=(4.7, 3.1))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.6)
ax.axis("off")


def caja(x, y, w, h, t, fc="0.93", lw=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=fc, ec="black", lw=lw))
    ax.text(x + w / 2, y + h / 2, t, ha="center", va="center")


W = 1.9
xs = [0.2, 2.7, 5.2, 7.7]
textos = ["ROM del chip\n(fija de\nfábrica)", "Cargador\n2.ª etapa\n+ firma", "Aplicación\n+ firma",
          "Imagen OTA\nnueva\n+ firma"]
for x, t, fc in zip(xs, textos, ["0.8", "0.93", "0.93", "0.93"]):
    caja(x, 3.3, W, 1.4, t, fc=fc)
for a, b in zip(xs, xs[1:]):
    ax.annotate("", xy=(b - 0.05, 4.0), xytext=(a + W + 0.1, 4.0),
                arrowprops=dict(arrowstyle="-|>", lw=1, color="black"))
    ax.text((a + W + b) / 2, 4.25, "verifica", ha="center", fontsize=6.5)
caja(0.2, 5.4, 4.4, 1.0, "eFuse: resumen SHA-256 de hasta\n3 claves públicas · SECURE_BOOT_EN", fc="0.85")
ax.annotate("", xy=(1.15, 4.75), xytext=(1.15, 5.35), arrowprops=dict(arrowstyle="-|>", lw=0.8, color="black"))
ax.text(7.6, 5.9, "Además, en la aplicación (80b):\nfirma ECDSA de la OTA\ncomprobada antes de marcar\nla ranura",
        ha="center", va="center", fontsize=6.5)
caja(0.2, 1.1, 9.4, 1.6, "Flash cifrada con XTS-AES: cargador, tabla de particiones,\naplicaciones y particiones "
     "«encrypted» (como nvs_keys).\nLa caché descifra al leer: quien copie la flash solo ve bytes cifrados.",
     fc="0.96")
caja(0.2, 0.15, 9.4, 0.65, "eFuse: clave XTS-AES (protegida contra lectura) · SPI_BOOT_CRYPT_CNT", fc="0.85")
salida = Path(__file__).parent / "png" / "80-cadena.png"
fig.savefig(salida, dpi=300)
print(salida)
