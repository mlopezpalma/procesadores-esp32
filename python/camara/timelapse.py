"""Monta en un vídeo las fotos del time-lapse (proyecto 66b).

    python camara/timelapse.py /media/sd/lapso lapso.avi --fps 24

Ordena los JPEG por nombre (00000.jpg, 00001.jpg…), los escala al
tamaño del primero y los escribe en MJPG dentro de un AVI, que se
abre en cualquier reproductor sin códecs extra.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2


def montar(carpeta: Path, salida: Path, fps: float = 24.0) -> int:
    fotos = sorted(Path(carpeta).glob("*.jpg"))
    if not fotos:
        raise FileNotFoundError(f"no hay .jpg en {carpeta}")
    primera = cv2.imread(str(fotos[0]))
    alto, ancho = primera.shape[:2]
    codec = cv2.VideoWriter_fourcc(*"MJPG")
    video = cv2.VideoWriter(str(salida), codec, fps, (ancho, alto))
    escritas = 0
    for f in fotos:
        img = cv2.imread(str(f))
        if img is None:
            print(f"{f.name}: dañada, se salta")
            continue
        if img.shape[:2] != (alto, ancho):
            img = cv2.resize(img, (ancho, alto))
        video.write(img)
        escritas += 1
    video.release()
    return escritas


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("salida", type=Path)
    ap.add_argument("--fps", type=float, default=24.0)
    a = ap.parse_args()
    n = montar(a.carpeta, a.salida, a.fps)
    print(f"{n} fotos -> {a.salida} ({n / a.fps:.1f} s de vídeo)")


if __name__ == "__main__":
    main()
