"""Solución 57.12 — Un transporte que reproduce un CSV de RegistroCsv.

Entrega las medidas con su ritmo original (las diferencias de t_pc),
multiplicado por `velocidad` (2 = el doble de rápido). Sirve para
probar gráficas, alarmas o el panel del capítulo 58 sin placa.

    from archivo import TransporteArchivo
    with TransporteArchivo("sesion.csv", velocidad=10) as t: ...
"""
from __future__ import annotations

import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from esp32pc.registro import leer  # noqa: E402
from esp32pc.transporte import Transporte  # noqa: E402


class TransporteArchivo(Transporte):
    nombre = "csv"

    def __init__(self, ruta: str, velocidad: float = 1.0):
        super().__init__()
        if velocidad <= 0:
            raise ValueError("la velocidad debe ser positiva")
        self.medidas_csv = leer(ruta)
        self.velocidad = velocidad

    def abrir(self) -> "TransporteArchivo":
        threading.Thread(target=self._reproducir, daemon=True).start()
        return self

    def _reproducir(self) -> None:
        anterior = None
        for m in self.medidas_csv:
            if anterior is not None:
                espera = (m.t_pc - anterior) / self.velocidad
                if self._parar.wait(max(0.0, espera)):
                    return                 # cerrar() durante la espera
            anterior = m.t_pc
            m.t_pc = time.time()           # llega ahora
            self._entregar(m)


# En esp32pc/transporte.py, dentro de conectar(), bastaría con:
#     if url.startswith("csv:"):
#         from archivo import TransporteArchivo
#         return TransporteArchivo(url[4:], **opciones)
