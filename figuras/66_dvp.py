"""Figuras 66-dvp-linea y 66-dvp-fotograma: tiempos del bus DVP.

Línea: PCLK, HREF y D[7:0] al principio y al final de una línea en
RGB565 (dos bytes por píxel). El sensor cambia el dato tras el flanco
de bajada de PCLK y el ESP32 lo toma en el de subida.
Fotograma: VSYNC y HREF en SVGA con los tiempos de la hoja de datos
del OV2640 (v1.6, figura 16): tLINE = 1190 tP, 800 tP de datos,
672 líneas por fotograma, VSYNC de 4 tLINE; a 30 fps, PCLK ≈ 24 MHz.
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans",
                     "savefig.dpi": 300})
G1, G2 = "0.55", "0.85"


def onda(ax, xs, niveles, y0, alto=0.7):
    """Escalones: niveles[i] vale entre xs[i] y xs[i+1]."""
    px, py = [], []
    for i, n in enumerate(niveles):
        px += [xs[i], xs[i + 1]]
        py += [y0 + n * alto] * 2
    ax.plot(px, py, color="black", lw=0.9)


def bus(ax, x0, x1, y0, texto, gris="white", alto=0.7, d=0.12):
    """Un valor del bus: hexágono alargado con su rótulo."""
    pts = [(x0, y0 + alto / 2), (x0 + d, y0 + alto), (x1 - d, y0 + alto),
           (x1, y0 + alto / 2), (x1 - d, y0), (x0 + d, y0),
           (x0, y0 + alto / 2)]
    ax.add_patch(plt.Polygon(pts, closed=True, fc=gris, ec="black",
                             lw=0.8))
    if texto:
        ax.text((x0 + x1) / 2, y0 + alto / 2, texto, ha="center",
                va="center", fontsize=7)


def linea():
    fig, ax = plt.subplots(figsize=(4.7, 2.0))
    n = 13                                  # periodos de PCLK dibujados
    # PCLK: sube en k + 0,5 y baja en k (el dato cambia al bajar)
    xs = [k * 0.5 for k in range(2 * n + 1)]
    onda(ax, xs, [k % 2 for k in range(2 * n)], 2.4)
    # HREF: alto del periodo 2 al 10 (con un corte en medio)
    onda(ax, [0, 2, 10, n], [0, 1, 0], 1.2)
    # D[7:0]: inválido, bytes, corte y bytes finales
    bus(ax, 0, 2, 0, "", G2)
    nombres = ["P0 alto", "P0 bajo", "P1 alto", None, None,
               "P319 alto", "P319 bajo"]
    xi = 2
    for nm in nombres:
        if nm is None:
            continue
        ancho = 1
        bus(ax, xi, xi + ancho, 0, nm.replace(" ", "\n"))
        xi += ancho
        if nm == "P1 alto":
            ax.text(xi + 1.5, 0.35, "…", ha="center", va="center",
                    fontsize=10)
            ax.text(xi + 1.5, 1.55, "…", ha="center", va="center",
                    fontsize=10)
            xi += 3
    bus(ax, xi, n, 0, "", G2)
    for k in (2, 3, 4, 8, 9):               # muestreo en la subida
        ax.plot([k + 0.5] * 2, [0.75, 2.4], color=G1, lw=0.5, ls=":")
    for y, t in ((2.75, "PCLK"), (1.55, "HREF"), (0.35, "D[7:0]")):
        ax.text(-0.2, y, t, ha="right", va="center")
    ax.annotate("", (3, 3.3), (2, 3.3),
                arrowprops=dict(arrowstyle="<->", lw=0.6))
    ax.text(2.5, 3.38, "tP", ha="center", va="bottom", fontsize=7)
    ax.text(8.5, 3.38, "el ESP32 lee D[7:0] en cada subida de PCLK",
            ha="center", va="bottom", fontsize=7)
    ax.text(6.5, -0.35, "QVGA en RGB565: 320 píxeles = 640 bytes "
            "= 640 ciclos de PCLK con HREF alto", ha="center",
            va="top", fontsize=7)
    ax.set_xlim(-1.6, n + 0.1)
    ax.set_ylim(-0.8, 3.8)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig("png/66-dvp-linea.png")
    plt.close(fig)


def c(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def fotograma():
    """Eje en unidades de tLINE; la espera tras VSYNC va comprimida."""
    tp = 1 / (1190 * 672 * 30)               # 30 fps en SVGA
    tl = 1190 * tp
    us = 1e6
    act = 800 / 1190                         # fracción de HREF alto
    fig, ax = plt.subplots(figsize=(4.7, 2.1))
    hueco = 1.6                              # 7415 tP, dibujado corto
    x_l = [4 + hueco + k for k in range(3)] + [4 + hueco + 4.2 + k
                                               for k in range(2)]
    fin = x_l[-1] + 1.3
    onda(ax, [0, 4, fin], [1, 0], 1.4)
    xs, nv = [0], []
    for k, a in enumerate(x_l):
        if k == 3:                           # corte entre líneas
            xs += [a - 0.7]
            nv += [0]
            xs[-1] = a - 0.7
        xs += [a, a + act]
        nv += [0, 1]
    xs += [fin]
    nv += [0]
    # quita el tramo del corte: se dibuja en dos trozos
    k_c = xs.index(x_l[3] - 0.7)
    onda(ax, xs[:k_c + 1], nv[:k_c], 0)
    onda(ax, xs[k_c:], nv[k_c:], 0)
    xc = x_l[2] + 1.6
    for y in (0.35, 1.75):
        ax.text(xc, y, "//", ha="center", va="center", fontsize=9)
    ax.text(4 + hueco / 2, 0.35, "//", ha="center", va="center",
            fontsize=9)

    def cota(a, b, y, texto, ha="center"):
        ax.annotate("", (b, y), (a, y),
                    arrowprops=dict(arrowstyle="<->", lw=0.6))
        xt = (a + b) / 2 if ha == "center" else a
        ax.text(xt, y + 0.07, texto, ha=ha, va="bottom", fontsize=7)
    cota(0, 4, 2.3, f"VSYNC: 4 tLINE ≈ {c(4 * tl * us, 0)} µs")
    cota(4, 4 + hueco, -0.35, f"7415 tP ≈ {c(7415 * tp * us, 0)} µs")
    a = x_l[0]
    cota(a, a + act, 0.95, "")
    ax.text(a + act / 2, 1.08, f"HREF alto: 800 tP ≈ "
            f"{c(800 * tp * us)} µs", ha="center", va="bottom",
            fontsize=7)
    cota(x_l[1], x_l[2], -0.35, "")
    ax.text(x_l[2] + 0.1, -0.45, f"tLINE = 1190 tP ≈ {c(tl * us)} µs",
            ha="left", va="top", fontsize=7)
    ax.text(x_l[3] + 0.5, 1.08, "600 líneas con datos",
            ha="center", va="bottom", fontsize=7)
    for y, t in ((1.75, "VSYNC"), (0.35, "HREF")):
        ax.text(-0.3, y, t, ha="right", va="center")
    ax.text(fin, -1.05, f"fotograma = 672 tLINE ≈ {c(672 * tl * 1e3)} ms"
            " (30 fps; PCLK ≈ 24 MHz)", ha="right", va="bottom",
            fontsize=7)
    ax.set_xlim(-2.2, fin + 0.1)
    ax.set_ylim(-1.1, 2.8)
    ax.axis("off")
    fig.tight_layout()
    fig.savefig("png/66-dvp-fotograma.png")
    plt.close(fig)


if __name__ == "__main__":
    linea()
    fotograma()
