"""Recibe por MQTT las fotos del proyecto 66d y las guarda en disco.

    python camara/recibir_fotos.py --broker 192.168.1.10 [--ver]

Se suscribe a libro/+/camara/foto (JPEG binario) y libro/+/camara/info
(JSON), guarda cada foto como fotos/<placa>/<fecha>.jpg y, con --ver,
la enseña en una ventana de OpenCV.
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt

TEMA_FOTO = "libro/+/camara/foto"
TEMA_INFO = "libro/+/camara/info"
INICIO_JPEG = b"\xff\xd8"          # marcador SOI de todo JPEG
FIN_JPEG = b"\xff\xd9"             # marcador EOI


def es_jpeg(datos: bytes) -> bool:
    return datos[:2] == INICIO_JPEG and datos[-2:] == FIN_JPEG


def placa_del_tema(tema: str) -> str:
    """«libro/a1b2c3/camara/foto» -> «a1b2c3»."""
    return tema.split("/")[1]


def ruta_foto(carpeta: Path, placa: str, instante: datetime) -> Path:
    return carpeta / placa / instante.strftime("%Y%m%d-%H%M%S-%f.jpg")


class Receptor:
    """Guarda fotos e info; no depende de la red para poder probarlo."""

    def __init__(self, carpeta: Path, ver: bool = False):
        self.carpeta = Path(carpeta)
        self.ver = ver
        self.guardadas: list[Path] = []
        self.info: dict[str, dict] = {}

    def mensaje(self, tema: str, datos: bytes) -> Path | None:
        placa = placa_del_tema(tema)
        if tema.endswith("/info"):
            self.info[placa] = json.loads(datos)
            return None
        if not es_jpeg(datos):
            print(f"{placa}: {len(datos)} bytes que no son JPEG")
            return None
        ruta = ruta_foto(self.carpeta, placa, datetime.now())
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_bytes(datos)
        self.guardadas.append(ruta)
        print(f"{placa}: {ruta.name} ({len(datos)} bytes)")
        if self.ver:
            self.ensenar(placa, datos)
        return ruta

    @staticmethod
    def ensenar(placa: str, datos: bytes) -> None:
        import cv2
        import numpy as np
        img = cv2.imdecode(np.frombuffer(datos, np.uint8),
                           cv2.IMREAD_COLOR)
        cv2.imshow(f"camara {placa}", img)
        cv2.waitKey(1)


def conectar(broker: str, puerto: int, receptor: Receptor,
             usuario: str = "", clave: str = "") -> mqtt.Client:
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    if usuario:
        c.username_pw_set(usuario, clave)

    def al_conectar(cliente, _u, _f, codigo, _p):
        if codigo == 0:
            cliente.subscribe([(TEMA_FOTO, 1), (TEMA_INFO, 1)])

    c.on_connect = al_conectar
    c.on_message = (lambda _c, _u, m:
                    receptor.mensaje(m.topic, m.payload))
    c.connect(broker, puerto, keepalive=30)
    return c


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--broker", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--usuario", default="")
    ap.add_argument("--clave", default="")
    ap.add_argument("--carpeta", default="fotos")
    ap.add_argument("--ver", action="store_true")
    a = ap.parse_args()
    receptor = Receptor(Path(a.carpeta), a.ver)
    cliente = conectar(a.broker, a.puerto, receptor, a.usuario, a.clave)
    cliente.loop_start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        cliente.loop_stop()


if __name__ == "__main__":
    main()
