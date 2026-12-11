"""Figuras 79.x — Las tres pestañas del panel domótico dibujadas por LVGL 9.6 en el PC, sin placa.

apps/lvgl-simulador/panel79/capturas79 compila la misma ui_panel.c y panel_logica.c del proyecto 79a, les da un día
simulado (una medida por minuto hasta las 16:00) y deja cada aparato en un estado distinto. Aquí se pasan a grises.
Si el programa no está compilado, se compila con CMake fuera del vault (~/.cache/fabrica-pio/sim-panel79), con el LVGL
que PlatformIO descargó para 79a. Escribe también calculos/cap79_simulador.json con la memoria de LVGL medida.
Salida: png/79-resumen.png, png/79-luces.png, png/79-graficas.png.
"""
import json
import subprocess
import tempfile
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parent.parent
APP = REPO / "apps" / "lvgl-simulador" / "panel79"
BUILD = Path.home() / ".cache" / "fabrica-pio" / "sim-panel79"
EXE = BUILD / "capturas79"


def compilar():
    lvgl = sorted((Path.home() / ".cache" / "fabrica-pio").glob("79a-*/libdeps/*/lvgl"))
    extra = [f"-DLVGL_DIR={lvgl[0]}"] if lvgl else []
    subprocess.run(["cmake", "-S", str(APP), "-B", str(BUILD), *extra], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["cmake", "--build", str(BUILD), "-j8", "--target", "capturas79"], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def leer_ppm(ruta: Path) -> np.ndarray:
    cab = ruta.read_bytes().split(b"\n", 3)
    w, h = map(int, cab[1].split())
    return np.frombuffer(cab[3], dtype=np.uint8)[: w * h * 3].reshape(h, w, 3)


compilar()   # CMake solo recompila lo que cambió
with tempfile.TemporaryDirectory() as d:
    r = subprocess.run([str(EXE), d], check=True, capture_output=True, text=True)
    medida = json.loads(r.stdout.strip().splitlines()[-1])
    imgs = {n: leer_ppm(Path(d) / f"panel-{n}.ppm") for n in ("resumen", "luces", "graficas")}
(REPO / "calculos" / "cap79_simulador.json").write_text(json.dumps(medida, indent=1) + "\n", encoding="utf-8")
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
for n, img in imgs.items():
    fig, ax = plt.subplots(figsize=(4.7, 4.7 * 480 / 800))
    gris = img @ np.array([0.299, 0.587, 0.114])
    ax.imshow(gris, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
    ax.set_axis_off()
    fig.subplots_adjust(0, 0, 1, 1)
    salida = Path(__file__).parent / "png" / f"79-{n}.png"
    fig.savefig(salida, dpi=300)
    plt.close(fig)
    print(salida)
