"""Figura 44-trama: la trama de acción de ESP-NOW, campo a campo.

Estructura de la guía de ESP-IDF v5.5 («ESP-NOW», Frame Format). Los
anchos de las cajas no son proporcionales: los números son bytes.
"""
import matplotlib.pyplot as plt

from _mensajes import caja, guardar, limpiar

fig, ax = plt.subplots(figsize=(4.7, 2.3))
arriba = [("Cabecera\nMAC", "24", 0.9), ("Categoría\n127", "1", 0.8),
          ("OUI\n18:FE:34", "3", 0.8), ("Aleatorio", "4", 0.8),
          ("Elemento del\nfabricante", "7–257", 1.05),
          ("FCS", "4", 0.45)]
x = 0.0
for texto, nbytes, w in arriba:
    caja(ax, x, 1.6, w, 0.55, texto, relleno="white")
    ax.text(x + w / 2, 2.22, nbytes + " B", ha="center", fontsize=7)
    if texto.startswith("Elemento"):
        x_el, w_el = x, w
    x += w
abajo = [("ID\n221", "1", 0.5), ("Long.", "1", 0.5),
         ("OUI\n18:FE:34", "3", 0.75), ("Tipo\n4", "1", 0.5),
         ("Versión", "1", 0.6), ("Cuerpo: tus datos", "0–250", 1.75)]
x0 = 0.1
x = x0
for texto, nbytes, w in abajo:
    caja(ax, x, 0.3, w, 0.55, texto)
    ax.text(x + w / 2, 0.15, nbytes + " B", ha="center", va="top",
            fontsize=7)
    x += w
for xa, xb in ((x_el, x0), (x_el + w_el, x)):
    ax.plot([xa, xb], [1.6, 0.85], color="0.4", lw=0.6, ls="--")
ax.text(2.85, 2.55, "43 B de cabeceras por trama + hasta 250 B de datos "
        "(v1.0)", ha="center", fontsize=7, weight="bold")
ax.set_xlim(-0.05, 5.75)
ax.set_ylim(-0.15, 2.7)
limpiar(ax)
guardar(fig, "44-trama.png")
