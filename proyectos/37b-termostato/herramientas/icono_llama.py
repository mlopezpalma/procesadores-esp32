"""Dibuja el icono de la llama (32 × 32, con transparencia) que se convierte con LVGLImage.py.
Uso: python icono_llama.py salida.png
"""
import sys

import numpy as np
import png  # pypng, la misma dependencia que LVGLImage.py

N = 32
y, x = np.mgrid[0:N, 0:N] + 0.5
# Llama: una gota (círculo abajo + punta arriba) con un hueco interior más claro
cx, cy = N / 2, 20.0
r = np.hypot(x - cx, y - cy)
punta = (y < cy) & (np.abs(x - cx) < (y - 3) * 0.55)
fuera = (r < 10) | punta
dentro = (np.hypot(x - cx, y - 23) < 5) | ((y < 23) & (y > 14) & (np.abs(x - cx) < (y - 14) * 0.5))
rgba = np.zeros((N, N, 4), dtype=np.uint8)
rgba[fuera] = (255, 90, 0, 255)        # naranja
rgba[dentro & fuera] = (255, 210, 0, 255)  # amarillo
with open(sys.argv[1], "wb") as f:
    png.Writer(N, N, greyscale=False, alpha=True).write(f, rgba.reshape(N, N * 4).tolist())
