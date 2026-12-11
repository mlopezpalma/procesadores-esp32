"""Empaqueta el Panel ESP32 con PyInstaller para el sistema en el que
se ejecuta (capítulo 58). PyInstaller no compila «en cruzado»: el
ejecutable de Windows se hace en Windows, el de macOS en macOS y el
de Linux en Linux (o en los tres a la vez con ci-github.yml).

    python empaquetar.py            # carpeta dist/PanelESP32/
    python empaquetar.py --un-archivo
    python empaquetar.py --tk       # la versión Tkinter

El resultado queda en ~/.cache/panel-esp32/dist (o en la carpeta
de la variable PANEL_SALIDA), nunca dentro del repositorio.
Al terminar arranca el ejecutable sin pantalla (Qt «offscreen») un
segundo, como prueba de humo, y anota tamaño y tiempos en
medidas-empaquetado-<sistema>.json (lo lee calculos/cap58.py).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PYTHON_LIBRO = AQUI.parents[1] / "python"     # esp32pc, ble, thread
# build/ y dist/ fuera del repositorio: pesan cientos de megas
SALIDA = Path(os.environ.get("PANEL_SALIDA",
                             Path.home() / ".cache" / "panel-esp32"))


def tamano_mb(ruta: Path) -> float:
    if ruta.is_file():
        return ruta.stat().st_size / 2**20
    # PyInstaller 6 usa enlaces simbólicos: no se cuentan dos veces
    return sum(f.stat().st_size for f in ruta.rglob("*")
               if f.is_file() and not f.is_symlink()) / 2**20


def ordenes_pyinstaller(tk: bool, un_archivo: bool) -> list[str]:
    nombre = "PanelESP32-Tk" if tk else "PanelESP32"
    o = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
         "--name", nombre, "--paths", str(PYTHON_LIBRO),
         "--windowed",                 # sin consola (Windows y macOS)
         "--distpath", str(SALIDA / "dist"),
         "--workpath", str(SALIDA / "build"),
         "--specpath", str(SALIDA / "build")]
    # lo que la otra versión usa y esta no: menos megas
    sobra = (["PySide6", "matplotlib"] if tk else
             ["tkinter", "gi", "matplotlib.backends.backend_tkagg",
              "matplotlib.backends.backend_gtk3agg"])
    for modulo in sobra:
        o += ["--exclude-module", modulo]
    if un_archivo:
        o.append("--onefile")
    if sys.platform == "darwin":       # identificador del paquete .app
        o += ["--osx-bundle-identifier", "es.fabrica.panelesp32"]
    return o + [str(AQUI / ("panel_tk.py" if tk else "panel_qt.py"))]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--tk", action="store_true")
    ap.add_argument("--un-archivo", action="store_true")
    a = ap.parse_args(argv)
    orden = ordenes_pyinstaller(a.tk, a.un_archivo)
    t0 = time.monotonic()
    subprocess.run(orden, check=True)
    segundos = time.monotonic() - t0
    nombre = orden[orden.index("--name") + 1]
    destino = SALIDA / "dist" / nombre
    ejecutable = destino if a.un_archivo else destino / nombre
    if sys.platform == "win32":
        ejecutable = ejecutable.with_suffix(".exe")
    entorno = dict(os.environ, QT_QPA_PLATFORM="offscreen",
                   PANEL_SALIR_MS="1000")
    t1 = time.monotonic()
    humo = subprocess.run([str(ejecutable)], env=entorno, timeout=120)
    arranque = time.monotonic() - t1
    medidas = {"sistema": f"{platform.system()} {platform.machine()}",
               "python": platform.python_version(),
               "segundos_empaquetado": round(segundos, 1),
               "tamano_mb": round(tamano_mb(
                   ejecutable if a.un_archivo else destino), 1),
               "segundos_arranque_humo": round(arranque, 2),
               "humo_ok": humo.returncode == 0,
               "un_archivo": a.un_archivo, "tk": a.tk}
    salida = AQUI / f"medidas-empaquetado-{platform.system().lower()}"\
        f"{'-tk' if a.tk else ''}{'-1' if a.un_archivo else ''}.json"
    salida.write_text(json.dumps(medidas, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps(medidas, indent=2))
    return 0 if medidas["humo_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
