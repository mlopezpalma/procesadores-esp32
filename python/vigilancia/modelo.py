"""Modelo de la aplicación de escritorio de la cámara 76a.

Todo lo que no es ventana: recibe los mensajes MQTT, lleva la lista
de cámaras y eventos, guarda las fotos en el PC por días y borra las
que caducan con la misma regla que la placa (retencion.py). La vista
(apps/vigilancia/vigilancia_tk.py) y el receptor de consola
(receptor.py) solo le pasan mensajes y pintan lo que dice.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import protocolo as P
from .retencion import caducada, dias_desde_civil


@dataclass
class Camara:
    id: str
    disponible: str = "?"
    estado: dict = field(default_factory=dict)
    eventos: list = field(default_factory=list)   # P.Evento, recientes
    ultima_foto: bytes = b""
    fotos: int = 0


class ModeloVigilancia:
    def __init__(self, carpeta: Path | str = "fotos-75",
                 dias_max: int = 7, max_eventos: int = 200,
                 reloj=time.time):
        self.carpeta = Path(carpeta)
        self.dias_max, self.max_eventos = dias_max, max_eventos
        self.reloj = reloj
        self.camaras: dict[str, Camara] = {}
        self.cambios: set[str] = set()       # qué hay que repintar

    def camara(self, id_placa: str) -> Camara:
        return self.camaras.setdefault(id_placa, Camara(id_placa))

    def procesar(self, tema: str, carga: bytes) -> str | None:
        """Un mensaje MQTT; devuelve una línea para el registro."""
        partes = P.partir(tema)
        if partes is None:
            return None
        id_placa, sub = partes
        c = self.camara(id_placa)
        self.cambios.add(id_placa)
        if sub == "disponible":
            c.disponible = carga.decode(errors="replace")
            return f"{id_placa}: {c.disponible}"
        if sub == "estado":
            c.estado = json.loads(carga)
            return None
        if sub == "evento":
            e = P.leer_evento(carga)
            c.eventos.insert(0, e)
            del c.eventos[self.max_eventos:]
            extra = f", {e.dur_s} s y {e.fotos} fotos" \
                if e.tipo == "fin" else ""
            return f"{id_placa}: evento {e.evento} {e.tipo}" \
                   f" (p = {e.p:.2f}{extra})"
        if sub == "foto":
            c.ultima_foto = bytes(carga)
            c.fotos += 1
            ruta = self.guardar(c, carga)
            return f"{id_placa}: foto de {len(carga)} B → {ruta}"
        return None

    def guardar(self, c: Camara, jpg: bytes) -> Path:
        t = dt.datetime.fromtimestamp(self.reloj())
        ev = c.eventos[0].evento if c.eventos else 0
        d = self.carpeta / c.id / t.strftime("%Y%m%d")
        d.mkdir(parents=True, exist_ok=True)
        ruta = d / f"{t:%H%M%S}-e{ev}-{c.fotos}.jpg"
        ruta.write_bytes(jpg)
        return ruta

    def purgar(self) -> list[Path]:
        """Borra las carpetas de día caducadas; devuelve cuáles."""
        hoy_f = dt.date.fromtimestamp(self.reloj())
        hoy = dias_desde_civil(hoy_f.year, hoy_f.month, hoy_f.day)
        borradas = []
        for d in sorted(self.carpeta.glob("*/*")):
            if d.is_dir() and caducada(d.name, hoy, self.dias_max):
                shutil.rmtree(d)
                borradas.append(d)
        return borradas

    @staticmethod
    def orden(id_placa: str, armar: bool) -> tuple[str, str]:
        return (P.base(id_placa) + P.T_ORDEN,
                "armar" if armar else "desarmar")
