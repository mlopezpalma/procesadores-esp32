"""Ve el streaming MJPEG de la placa (proyectos 66c, 66f y 67b).

    python camara/ver_stream.py http://192.168.1.50:81/stream
    python camara/ver_stream.py URL --opencv     # lo abre OpenCV

Por defecto separa los JPEG con mjpeg.py y los decodifica con
cv2.imdecode; así mide los fotogramas por segundo y el caudal que
llegan de verdad. Con --opencv usa cv2.VideoCapture, que lo hace
por dentro (con FFmpeg). «s» guarda una foto; «q» o Esc salen.
"""
from __future__ import annotations

import argparse
import time

import cv2
import numpy as np

try:
    from . import mjpeg
except ImportError:                          # ejecutado como script
    import mjpeg  # type: ignore[no-redef]


class Medidor:
    """Fotogramas por segundo y kB/s en ventanas de un segundo."""

    def __init__(self) -> None:
        self.t0, self.n, self.bytes = time.monotonic(), 0, 0
        self.fps, self.kbs = 0.0, 0.0

    def suma(self, largo: int, ahora: float | None = None) -> None:
        ahora = time.monotonic() if ahora is None else ahora
        self.n += 1
        self.bytes += largo
        if ahora - self.t0 >= 1.0:
            self.fps = self.n / (ahora - self.t0)
            self.kbs = self.bytes / 1000 / (ahora - self.t0)
            self.t0, self.n, self.bytes = ahora, 0, 0


def fotogramas(url: str, usar_opencv: bool):
    """(imagen, bytes del JPEG) de cada fotograma; 0 si no se sabe."""
    if usar_opencv:
        cap = cv2.VideoCapture(url)
        while True:
            ok, img = cap.read()
            if not ok:
                return
            yield img, 0
    for jpeg in mjpeg.abrir(url):
        datos = np.frombuffer(jpeg, np.uint8)
        img = cv2.imdecode(datos, cv2.IMREAD_COLOR)
        yield img, len(jpeg)


def ver(url: str, usar_opencv: bool) -> None:
    medidor = Medidor()
    for img, largo in fotogramas(url, usar_opencv):
        if img is None:
            break
        medidor.suma(largo)
        texto = f"{medidor.fps:.1f} fps  {medidor.kbs:.0f} kB/s"
        cv2.putText(img, texto, (8, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (0, 255, 0), 2)
        cv2.imshow("stream", img)
        tecla = cv2.waitKey(1) & 0xFF
        if tecla == ord("s"):
            cv2.imwrite(time.strftime("foto-%H%M%S.jpg"), img)
        elif tecla in (ord("q"), 27):
            break
    cv2.destroyAllWindows()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("url")
    ap.add_argument("--opencv", action="store_true")
    a = ap.parse_args()
    ver(a.url, a.opencv)


if __name__ == "__main__":
    main()
