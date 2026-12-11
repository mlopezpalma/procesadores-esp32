"""Caudal WiFi: lanza iperf3 contra el ESP32 (proyecto 40b) y lo
compara con el teórico de repo/calculos/cap40.py.

Uso (Linux, Windows o macOS, con iperf3 instalado en el PATH):
    python caudal.py 192.168.1.50            # PC -> ESP32
    python caudal.py 192.168.1.50 --inverso  # ESP32 -> PC
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys


def buscar_iperf3() -> str | None:
    """Ruta de iperf3: variable IPERF3 o el PATH (iperf3.exe en Windows)."""
    return os.environ.get("IPERF3") or shutil.which("iperf3")


def mbit_s(informe: dict) -> dict:
    """Extrae los Mbit/s de emisor y receptor del JSON de «iperf3 -J»."""
    fin = informe["end"]
    return {"emisor": fin["sum_sent"]["bits_per_second"] / 1e6,
            "receptor": fin["sum_received"]["bits_per_second"] / 1e6}


def medir(ip: str, segundos: int = 10, inverso: bool = False,
          puerto: int = 5201) -> dict:
    exe = buscar_iperf3()
    if not exe:
        raise FileNotFoundError("instala iperf3 o pon su ruta en IPERF3")
    orden = [exe, "-c", ip, "-p", str(puerto), "-t", str(segundos), "-J"]
    if inverso:
        orden.append("-R")
    r = subprocess.run(orden, capture_output=True, text=True,
                       timeout=segundos + 20)
    informe = json.loads(r.stdout)
    if "error" in informe:
        raise RuntimeError(informe["error"])
    return mbit_s(informe)


def eficiencia(medido: float, teorico: float) -> float:
    """Fracción del caudal teórico que se ha conseguido."""
    return medido / teorico


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    r = medir(sys.argv[1], inverso="--inverso" in sys.argv)
    print(f"receptor: {r['receptor']:.2f} Mbit/s".replace(".", ","))
