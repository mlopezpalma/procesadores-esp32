"""Solución 58.11 — El modelo del panel con una alarma de umbral.

Solo cambia el modelo: hereda de ModeloPanel y reutiliza la Alarma
con histéresis de la solución 57.9. La vista se entera porque el
modelo marca el cambio «alarma»; panel_qt.py solo tendría que
pintar ese texto en rojo (o en negrita, en un libro en grises).
"""
from __future__ import annotations

import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "apps" / "panel"))
sys.path.insert(0, str(AQUI.parent / "57-e9-alarma-histeresis"))
from alarma import Alarma  # noqa: E402
from panel_modelo import ModeloPanel, decimal  # noqa: E402


class ModeloConAlarma(ModeloPanel):
    def __init__(self, alta: float, baja: float, **kw):
        super().__init__(**kw)
        self.alarma = Alarma(alta, baja)

    def _medida(self, m) -> None:
        super()._medida(m)
        aviso = self.alarma.nueva(m)
        if aviso:
            self.anotar(f"{aviso}: {decimal(m.temp)} °C")
            self.cambios.add("alarma")

    def texto_alarma(self) -> str:
        return "ALARMA" if self.alarma.activa else ""
