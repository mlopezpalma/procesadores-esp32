"""eFuse VIRTUALES: enseña, sin placa, que quemar un eFuse no tiene vuelta atrás.

Usa `espefuse --virt` (esptool 5.6.0 del paquete tool-esptoolpy de PlatformIO), que simula los eFuse en un archivo
del PC. Este programa se niega a ejecutar nada sin --virt: no puede tocar una placa real.

    python -m seguridad.efuse_virtual esp32s3
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

PAQUETE = Path.home() / ".platformio" / "packages" / "tool-esptoolpy"
PYTHON_PIO = Path.home() / ".platformio" / "penv" / "bin" / "python"


def disponible() -> bool:
    return (PAQUETE / "espefuse.py").is_file() and PYTHON_PIO.is_file()


def espefuse(chip: str, archivo: Path, *args: str) -> subprocess.CompletedProcess:
    orden = [str(PYTHON_PIO), str(PAQUETE / "espefuse.py"), "--chip", chip, "--virt",
             "--path-efuse-file", str(archivo), *args]
    if "--virt" not in orden:          # defensa: nunca contra un puerto serie
        raise RuntimeError("solo en modo virtual")
    return subprocess.run(orden, capture_output=True, text=True, timeout=120)


def valor(chip: str, archivo: Path, nombre: str) -> str:
    r = espefuse(chip, archivo, "summary", nombre)
    for l in r.stdout.splitlines():
        if l.startswith(nombre + " "):
            return l.split("=", 1)[1].strip()
    raise ValueError(f"{nombre} no aparece en el resumen")


def demostrar(chip: str = "esp32s3", nombre: str = "DIS_PAD_JTAG") -> dict:
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "efuses.bin"
        antes = valor(chip, f, nombre)
        quema = espefuse(chip, f, "--do-not-confirm", "burn-efuse", nombre, "1")
        despues = valor(chip, f, nombre)
        vuelta = espefuse(chip, f, "--do-not-confirm", "burn-efuse", nombre, "0")
        final = valor(chip, f, nombre)
    return {"antes": antes, "despues": despues, "final": final,
            "aviso": "irreversible" in (quema.stdout + quema.stderr),
            "vuelta_rechazada": vuelta.returncode != 0,
            "mensaje_vuelta": next((l for l in (vuelta.stdout + vuelta.stderr).splitlines()
                                    if "not accepted" in l), "")}


if __name__ == "__main__":
    if not disponible():
        sys.exit("falta tool-esptoolpy de PlatformIO")
    for k, v in demostrar(*(sys.argv[1:2] or ["esp32s3"])).items():
        print(f"{k}: {v}")
