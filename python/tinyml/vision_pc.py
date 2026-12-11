"""Visión en el PC: recibe el vídeo MJPEG del ESP32 y detecta objetos.

El ESP32 (proyecto 68e) sirve la cámara en http://IP/flujo como
multipart/x-mixed-replace. Este programa separa las imágenes JPEG del
flujo, ejecuta un detector YOLOX con el módulo DNN de OpenCV y
devuelve el resultado a la placa por HTTP (/deteccion?…), que
enciende su LED si hay una persona.

Modelo: object_detection_yolox_2022nov.onnx de OpenCV Zoo (Apache 2.0,
80 clases de COCO, entrada 640×640). No se usa ultralytics: su licencia
AGPL-3.0 alcanza también a los modelos entrenados con ella.

Uso:
    python -m tinyml.vision_pc --ip 192.168.1.50 \
        --modelo object_detection_yolox_2022nov.onnx
"""
from __future__ import annotations

import argparse
import sys
import time
import urllib.request
from typing import Iterable, Iterator

import numpy as np

LADO = 640
PASOS = (8, 16, 32)
PERSONA = 0  # índice de «person» en COCO


# ------------------------------------------------------------- MJPEG
def imagenes_mjpeg(trozos: Iterable[bytes]) -> Iterator[bytes]:
    """Separa los JPEG de un flujo multipart buscando FFD8 … FFD9.

    No se fía de las cabeceras: busca el marcador de inicio de imagen
    (SOI, FF D8) y el de fin (EOI, FF D9), que es lo robusto cuando se
    pierden trozos."""
    bufer = b""
    for t in trozos:
        bufer += t
        while True:
            a = bufer.find(b"\xff\xd8")
            if a < 0:
                bufer = bufer[-1:]
                break
            b = bufer.find(b"\xff\xd9", a + 2)
            if b < 0:
                bufer = bufer[a:]
                break
            yield bufer[a:b + 2]
            bufer = bufer[b + 2:]


def _trozos_http(url: str, tam: int = 4096) -> Iterator[bytes]:
    with urllib.request.urlopen(url, timeout=10) as r:
        while True:
            t = r.read(tam)
            if not t:
                return
            yield t


# ------------------------------------------------------------- YOLOX
def _rejillas():
    rejas, pasos = [], []
    for s in PASOS:
        g = LADO // s
        xv, yv = np.meshgrid(np.arange(g), np.arange(g))
        rejas.append(np.stack((xv, yv), 2).reshape(-1, 2))
        pasos.append(np.full((g * g, 1), s))
    return np.concatenate(rejas), np.concatenate(pasos)


def decodificar_yolox(salida: np.ndarray, umbral: float = 0.5):
    """(8400, 85) → [(x0, y0, x1, y1, prob, clase)], píxeles de 640×640.

    Igual que yolox.py de OpenCV Zoo:
    centro = (celda + desplazamiento) · paso; ancho y alto = e^v · paso;
    prob = objetividad · probabilidad de la clase."""
    rejas, pasos = _rejillas()
    d = salida.astype(np.float64)
    centro = (d[:, :2] + rejas) * pasos
    tam = np.exp(d[:, 2:4]) * pasos
    prob = d[:, 4:5] * d[:, 5:]
    clase = prob.argmax(1)
    p = prob.max(1)
    sel = p >= umbral
    cajas = np.hstack([centro - tam / 2, centro + tam / 2])[sel]
    return [(*map(float, c), float(q), int(k))
            for c, q, k in zip(cajas, p[sel], clase[sel])]


def iou(a, b) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (
        b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def nms(cajas, umbral_iou: float = 0.45):
    """Supresión de no máximos por clase: de cada grupo de cajas que se
    solapan más que umbral_iou se queda la más probable."""
    quedan = []
    for c in sorted(cajas, key=lambda t: -t[4]):
        if all(q[5] != c[5] or iou(q, c) <= umbral_iou for q in quedan):
            quedan.append(c)
    return quedan


def preparar(bgr):
    """Letterbox como la demo de OpenCV Zoo: RGB, escala sin deformar,
    relleno gris 114 abajo y a la derecha. Devuelve blob y escala."""
    import cv2
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    r = min(LADO / rgb.shape[0], LADO / rgb.shape[1])
    tam = (int(rgb.shape[1] * r), int(rgb.shape[0] * r))
    lienzo = np.full((LADO, LADO, 3), 114.0, np.float32)
    lienzo[:tam[1], :tam[0]] = cv2.resize(
        rgb, tam, interpolation=cv2.INTER_LINEAR)
    return np.transpose(lienzo, (2, 0, 1))[None], r


def principal(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--ip", required=True)
    p.add_argument("--modelo", required=True)
    p.add_argument("--umbral", type=float, default=0.5)
    p.add_argument("--ver",
                   action="store_true",
                   help="abre una ventana con las cajas")
    a = p.parse_args(argv)
    import cv2
    red = cv2.dnn.readNet(a.modelo)
    t_ant = time.time()
    for jpeg in imagenes_mjpeg(_trozos_http(f"http://{a.ip}/flujo")):
        img = cv2.imdecode(np.frombuffer(jpeg, np.uint8),
                           cv2.IMREAD_COLOR)
        if img is None:
            continue
        blob, r = preparar(img)
        red.setInput(blob)
        salida = red.forward(red.getUnconnectedOutLayersNames())[0][0]
        cajas = nms(decodificar_yolox(salida, a.umbral))
        personas = sum(1 for c in cajas if c[5] == PERSONA)
        ahora = time.time()
        print(
            f"{1 / (ahora - t_ant):4.1f} img/s  {len(cajas)} objetos, "
            f"{personas} personas"
        )
        t_ant = ahora
        try:  # aviso a la placa
            urllib.request.urlopen(
                f"http://{a.ip}/deteccion?personas={personas}",
                timeout=1)
        except OSError:
            pass
        if a.ver:
            for x0, y0, x1, y1, q, k in cajas:
                cv2.rectangle(img, (int(x0 / r), int(y0 / r)),
                              (int(x1 / r), int(y1 / r)), (0, 255, 0),
                              2)
            cv2.imshow("ESP32", img)
            if cv2.waitKey(1) == 27:
                break
    return 0


if __name__ == "__main__":
    sys.exit(principal())
