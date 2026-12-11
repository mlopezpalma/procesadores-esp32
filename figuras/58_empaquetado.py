"""Figura 58-empaquetado: del código al programa que se reparte, en
cada sistema. Herramientas: PyInstaller 6 (no compila en cruzado);
macOS: codesign con «Developer ID Application», notarytool y stapler
(documentación de Apple «Notarizing macOS software before
distribution»); Windows: signtool con un certificado Authenticode y
la reputación de SmartScreen (documentación de Microsoft); Linux:
sin firma obligatoria (tar.gz, AppImage o paquete de la distribución).
"""
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

import tiempos

fig, ax = plt.subplots(figsize=(4.7, 3.0))
ax.set_xlim(0, 10)
ax.set_ylim(0, 6.2)
ax.axis("off")


def caja(x, y, w, h, texto, gris="1.0", tam=7):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.02,rounding_size=0.06",
                                fc=gris, ec="black", lw=0.7))
    ax.text(x + w / 2, y + h / 2, texto, ha="center", va="center",
            fontsize=tam)


caja(0.1, 2.35, 2.2, 1.5, "panel_qt.py\n+ esp32pc\n+ PySide6",
     gris=tiempos.GRIS_CLARO)
filas = [("Linux", "PyInstaller\nen Linux", "carpeta o\nAppImage",
          "sin firma\nobligatoria"),
         ("Windows", "PyInstaller\nen Windows", "PanelESP32.exe",
          "signtool\n(Authenticode)\n→ SmartScreen"),
         ("macOS", "PyInstaller\nen macOS", "PanelESP32.app",
          "codesign → notarytool\n→ stapler")]
for k, (so, paso1, art, firma) in enumerate(filas):
    y = 4.45 - k * 2.05
    ax.annotate("", (2.8, y + 0.6), (2.3, 3.1),
                arrowprops=dict(arrowstyle="->", lw=0.7))
    caja(2.8, y, 2.0, 1.2, f"{so}:\n{paso1}")
    caja(5.1, y, 1.9, 1.2, art)
    caja(7.3, y, 2.6, 1.2, firma, gris=tiempos.GRIS_CLARO)
    for xa, xb in ((4.8, 5.1), (7.0, 7.3)):
        ax.annotate("", (xb, y + 0.6), (xa, y + 0.6),
                    arrowprops=dict(arrowstyle="->", lw=0.7))
fig.tight_layout()
fig.savefig(tiempos.AQUI / "png/58-empaquetado.png", dpi=300)
