"""Figura 66-caudal: caudal que escribe la cámara en memoria a 30 fps.

Bytes por fotograma (ancho x alto x bytes por píxel) por 30 fps, en
RGB565 y en grises, frente al máximo teórico de la PSRAM con la
configuración del núcleo 3.3.13 (80 MHz: 4 bits por ciclo en el ESP32
y 8 por flanco en el S3, que es DTR). Escala logarítmica.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "savefig.dpi": 300})
RES = [("QQVGA", 160, 120), ("QVGA", 320, 240), ("VGA", 640, 480),
       ("SVGA", 800, 600), ("UXGA", 1600, 1200)]
fig, ax = plt.subplots(figsize=(4.7, 2.4))
x = range(len(RES))
rgb = [w * h * 2 * 30 / 1e6 for _, w, h in RES]
gris = [w * h * 30 / 1e6 for _, w, h in RES]
ax.bar([i - 0.2 for i in x], rgb, 0.38, color="0.35", label="RGB565")
ax.bar([i + 0.2 for i in x], gris, 0.38, color="0.75", ec="black",
       lw=0.4, label="grises (en memoria)")
for y, t in ((40, "PSRAM ESP32: 40 MB/s"), (160, "PSRAM S3 (DTR): 160 MB/s")):
    ax.axhline(y, color="black", lw=0.7, ls="--")
    ax.text(1.6, y * 1.06, t, fontsize=7, va="bottom", ha="center")
ax.set_yscale("log")
ax.set_xticks(list(x), [r for r, _, _ in RES])
ax.set_ylabel("MB/s a 30 fps")
ax.set_ylim(0.3, 2000)
ax.yaxis.set_major_formatter(plt.FuncFormatter(
    lambda v, _: f"{v:g}".replace(".", ",")))
ax.legend(loc="upper left", fontsize=7, frameon=False, ncol=2)
for lado in ("top", "right"):
    ax.spines[lado].set_visible(False)
fig.tight_layout()
fig.savefig("png/66-caudal.png")
