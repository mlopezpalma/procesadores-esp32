"""Figura 37.3 — La interfaz del termostato dibujada por LVGL 9.6 en el PC, sin placa.

El programa apps/lvgl-simulador/capturas compila la misma ui_termostato.c del proyecto 37b, la dibuja en
memoria, pulsa «Ajustes» con un dedo virtual y guarda las dos pantallas. Aquí se pasan a grises.
Si el programa no está compilado, se compila con CMake usando el LVGL que PlatformIO descargó para 37b.
Salida: png/37-simulador.png.
"""
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parent.parent
APP = REPO / "apps" / "lvgl-simulador"
EXE = APP / "build" / "capturas"


def compilar():
    lvgl = sorted((REPO / "proyectos").glob("37*/.pio/libdeps/*/lvgl"))
    extra = [f"-DLVGL_DIR={lvgl[0]}"] if lvgl else []
    subprocess.run(["cmake", "-S", str(APP), "-B", str(APP / "build"), *extra], check=True,
                   stdout=subprocess.DEVNULL)
    subprocess.run(["cmake", "--build", str(APP / "build"), "-j8", "--target", "capturas"], check=True,
                   stdout=subprocess.DEVNULL)


def leer_ppm(ruta: Path) -> np.ndarray:
    datos = ruta.read_bytes()
    cab = datos.split(b"\n", 3)                  # P6, «ancho alto», 255, píxeles
    w, h = map(int, cab[1].split())
    return np.frombuffer(cab[3], dtype=np.uint8)[: w * h * 3].reshape(h, w, 3)


if not EXE.exists():
    compilar()
with tempfile.TemporaryDirectory() as d:
    subprocess.run([str(EXE), d], check=True, stdout=subprocess.DEVNULL)
    imgs = [leer_ppm(Path(d) / f"termostato-{n}.ppm") for n in ("principal", "ajustes")]
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ejes = plt.subplots(1, 2, figsize=(4.7, 1.95))
for ax, img, t in zip(ejes, imgs, ("Pantalla principal", "Ajustes (tras la animación)")):
    gris = img @ np.array([0.299, 0.587, 0.114])
    ax.imshow(gris, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
    ax.set_title(t, fontsize=7.5)
    ax.set_xticks([])
    ax.set_yticks([])
fig.tight_layout()
salida = Path(__file__).parent / "png" / "37-simulador.png"
fig.savefig(salida, dpi=300)
print(salida)
