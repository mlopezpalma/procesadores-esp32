"""Capítulo 66, ejercicio 8: recibir_fotos.py con --max N.

Receptor con límite: tras guardar una foto, borra las más antiguas de
esa placa hasta dejar N. Los nombres llevan fecha y hora con
microsegundos (AAAAMMDD-HHMMSS-ffffff.jpg), así que el orden
alfabético es el orden temporal.

    python podar.py --broker 127.0.0.1 --max 100
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from camara import recibir_fotos as R  # noqa: E402


def podar(carpeta: Path, maximo: int) -> list[Path]:
    """Deja como mucho `maximo` .jpg; devuelve los borrados."""
    if maximo < 1:
        raise ValueError("maximo debe ser al menos 1")
    fotos = sorted(Path(carpeta).glob("*.jpg"))
    sobran = fotos[:max(0, len(fotos) - maximo)]
    for f in sobran:
        f.unlink()
    return sobran


class ReceptorConMaximo(R.Receptor):
    def __init__(self, carpeta: Path, maximo: int, ver: bool = False):
        super().__init__(carpeta, ver)
        self.maximo = maximo

    def mensaje(self, tema: str, datos: bytes):
        ruta = super().mensaje(tema, datos)
        if ruta is not None:
            podar(ruta.parent, self.maximo)
        return ruta


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--broker", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--carpeta", default="fotos")
    ap.add_argument("--max", type=int, default=100)
    a = ap.parse_args()
    rec = ReceptorConMaximo(Path(a.carpeta), a.max)
    cliente = R.conectar(a.broker, a.puerto, rec)
    cliente.loop_start()
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        cliente.loop_stop()


if __name__ == "__main__":
    main()
