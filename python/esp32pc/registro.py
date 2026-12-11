"""Registro de medidas en CSV, legible por una hoja de cálculo.

Una fila por medida, con la hora del PC en ISO 8601 (UTC) y el reloj
de la placa: así se ven a la vez los huecos de la red (saltos de
t_pc) y los reinicios de la placa (t_ms que vuelve a empezar). Se
vacía al disco cada `cada` filas: si el programa muere, se pierden
como mucho esas.
"""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from .mensajes import Medida

COLUMNAS = ["t_pc", "origen", "id", "t_ms", "temp", "led"]


class RegistroCsv:
    def __init__(self, ruta: str | Path, cada: int = 10):
        self.ruta, self.cada = Path(ruta), cada
        nuevo = not self.ruta.exists() or self.ruta.stat().st_size == 0
        # newline="": csv pone sus propios fines de línea (\r\n)
        self.f = open(self.ruta, "a", newline="", encoding="utf-8")
        self.w = csv.writer(self.f)
        if nuevo:
            self.w.writerow(COLUMNAS)
        self.filas = 0

    def anotar(self, m: Medida) -> None:
        hora = datetime.fromtimestamp(m.t_pc, timezone.utc)
        self.w.writerow([hora.isoformat(timespec="milliseconds"),
                         m.origen, m.id, m.t_ms,
                         "" if m.temp is None else f"{m.temp:.2f}",
                         int(m.led)])
        self.filas += 1
        if self.filas % self.cada == 0:
            self.f.flush()

    def cerrar(self) -> None:
        self.f.close()

    def __enter__(self) -> "RegistroCsv":
        return self

    def __exit__(self, *exc) -> None:
        self.cerrar()


def leer(ruta: str | Path) -> list[Medida]:
    """Las medidas de un CSV escrito por RegistroCsv."""
    salida = []
    with open(ruta, newline="", encoding="utf-8") as f:
        for fila in csv.DictReader(f):
            t_pc = datetime.fromisoformat(fila["t_pc"]).timestamp()
            salida.append(Medida(
                int(fila["t_ms"]),
                float(fila["temp"]) if fila["temp"] else None,
                fila["led"] == "1", fila["id"], fila["origen"], t_pc))
    return salida
