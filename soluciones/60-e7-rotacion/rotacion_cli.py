"""Ejercicio 60.7: rotacion.py con el número de copias por opción.

    python3 rotacion_cli.py guardadas/ --dias 14 --semanas 8 --borrar

Reutiliza conservar() de python/infra/rotacion.py: solo cambia la
línea de órdenes. Valida que los números no sean negativos.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))
from infra.rotacion import conservar  # noqa: E402


def no_negativo(texto: str) -> int:
    n = int(texto)
    if n < 0:
        raise argparse.ArgumentTypeError("tiene que ser 0 o más")
    return n


def opciones(argv=None) -> argparse.Namespace:
    ap = argparse.ArgumentParser()
    ap.add_argument("carpeta", type=Path)
    ap.add_argument("--dias", type=no_negativo, default=7)
    ap.add_argument("--semanas", type=no_negativo, default=4)
    ap.add_argument("--meses", type=no_negativo, default=6)
    ap.add_argument("--borrar", action="store_true")
    return ap.parse_args(argv)


def main(argv=None) -> list[str]:
    a = opciones(argv)
    todos = [p.name for p in a.carpeta.iterdir()]
    quedan = conservar(todos, a.dias, a.semanas, a.meses)
    sobran = sorted(set(todos) - quedan)
    for n in sobran:
        p = a.carpeta / n
        print(("borro " if a.borrar else "sobra ") + n)
        if a.borrar:
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    return sobran


if __name__ == "__main__":
    main()
