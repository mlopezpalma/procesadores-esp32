"""Cámara 76a simulada: publica lo mismo que la placa, sin placa.

Recorre una secuencia de probabilidades con decision.py y publica el
estado, los eventos y fotos JPEG sintéticas (con las zonas tapadas)
en los mismos temas. Sirve para probar la web, la aplicación de
escritorio y Home Assistant antes de tener la cámara:

    python -m vigilancia.simulada --host localhost
"""
from __future__ import annotations

import argparse
import io
import json
import time

import numpy as np
import paho.mqtt.client as mqtt
from PIL import Image, ImageDraw

from . import protocolo as P
from .decision import FIN, FOTO, INICIO, Decision, Entrada
from .imagen import enmascarar

ZONAS = [(0, 0, 320, 40), (260, 40, 60, 80)]   # las de vision.cpp


def foto_sintetica(n: int, zonas=ZONAS) -> bytes:
    """Imagen gris de 320 × 240 con una «persona» (un rectángulo y
    una cabeza) que se desplaza, con las zonas tapadas."""
    img = Image.new("L", (320, 240), 170)
    d = ImageDraw.Draw(img)
    x = 60 + 20 * n
    d.rectangle([x, 90, x + 40, 220], fill=60)
    d.ellipse([x + 8, 55, x + 32, 85], fill=80)
    a = np.array(img)
    enmascarar(a, zonas)
    buf = io.BytesIO()
    Image.fromarray(a).save(buf, "JPEG", quality=80)
    return buf.getvalue()


def escena(segundos_vacia=4.0, segundos_persona=6.0, periodo_ms=200):
    """Probabilidades de una escena: vacía, alguien 6 s y vacía."""
    n0 = int(segundos_vacia * 1000 / periodo_ms)
    n1 = int(segundos_persona * 1000 / periodo_ms)
    rng = np.random.default_rng(75)
    vacia = np.clip(rng.normal(0.08, 0.05, n0), 0, 1)
    gente = np.clip(rng.normal(0.85, 0.06, n1), 0, 1)
    fin = np.clip(rng.normal(0.08, 0.05, 2 * n0), 0, 1)
    return np.round(np.concatenate([vacia, gente, fin]), 2)


class CamaraSimulada:
    def __init__(self, host="127.0.0.1", puerto=1883, id_placa="5im75a",
                 periodo_ms=200, reloj=time.time):
        self.id, self.base = id_placa, P.base(id_placa)
        self.periodo_ms, self.reloj = periodo_ms, reloj
        self.decision = Decision()
        self.armada = True
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             "sim-" + id_placa)
        self.c.will_set(self.base + P.T_DISPONIBLE, "offline", 1, True)
        self.c.on_message = self._orden
        self.c.connect(host, puerto)
        self.c.loop_start()
        self._pub(P.T_DISPONIBLE, "online", retener=True)
        self.c.subscribe(self.base + P.T_ORDEN, 1)
        tema, carga = P.descubrimiento(id_placa)
        self.c.publish(tema, json.dumps(carga), 1,
                       True).wait_for_publish()
        self.estado()

    def _pub(self, sub, carga, retener=False, esperar=True):
        m = self.c.publish(self.base + sub, carga, 1, retener)
        if esperar:              # nunca dentro de un callback de paho:
            m.wait_for_publish()  # su hilo es el que tiene que enviar

    def _orden(self, c, u, m):
        o = m.payload.decode(errors="replace")
        if o in ("armar", "desarmar"):
            self.armada = o == "armar"
            self.estado(esperar=False)

    def estado(self, esperar=True):
        self._pub(P.T_ESTADO, P.estado_json(
            self.armada, False, self.decision.activo,
            self.decision.evento), retener=True, esperar=esperar)

    def correr(self, ps, tiempo_real=False):
        n_foto = 0
        for i, p in enumerate(ps):
            t_ms = i * self.periodo_ms
            a = self.decision.paso(Entrada(t_ms, float(p), self.armada))
            d, ahora = self.decision, int(self.reloj())
            if a & INICIO:
                self._pub(P.T_EVENTO, P.evento_json(P.Evento(
                    d.evento, "inicio", ahora, float(p), d.fotos, 0)))
                self.estado()
            if a & FOTO:
                n_foto += 1
                self._pub(P.T_FOTO, foto_sintetica(n_foto))
            if a & FIN:
                dur = (t_ms - d.t_inicio) // 1000
                self._pub(P.T_EVENTO, P.evento_json(P.Evento(
                    d.evento, "fin", ahora, float(p), d.fotos, dur)))
                self.estado()
            if tiempo_real:
                time.sleep(self.periodo_ms / 1000)

    def cerrar(self):
        """Desconexión limpia: el broker NO publica el último deseo."""
        self.c.loop_stop()
        self.c.disconnect()

    def apagar(self):
        """Como quitar la alimentación: se corta el TCP sin enviar
        DISCONNECT y el broker publica «offline» (último deseo)."""
        self.c.loop_stop()
        import socket
        s = self.c.socket()
        if s is not None:
            s.shutdown(socket.SHUT_RDWR)
            s.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    a = ap.parse_args()
    cam = CamaraSimulada(a.host, a.puerto)
    print(f"Publicando en {cam.base}/... (Ctrl+C para salir)")
    try:
        while True:
            cam.correr(escena(), tiempo_real=True)
    except KeyboardInterrupt:
        cam.cerrar()


if __name__ == "__main__":
    main()
