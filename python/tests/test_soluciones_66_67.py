"""Pruebas de las soluciones con código de los capítulos 66 y 67.

- 66-e8: podar() deja las N fotos más recientes de cada placa.
- 67-e7: la apertura de morfologia.h (g++) y la de morfologia.py dan
  lo mismo, y borra las manchas de ruido sin tocar las grandes.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "soluciones" / "66-e8-max"))
sys.path.insert(0, str(REPO / "soluciones" / "67-e7-morfologia"))

import morfologia as M  # noqa: E402
from podar import ReceptorConMaximo, podar  # noqa: E402
from vision import algoritmos as A, generar_imagenes as G, pgm  # noqa: E402

JPEG = b"\xff\xd8" + b"x" * 100 + b"\xff\xd9"


def test_podar_deja_las_mas_recientes(tmp_path):
    for i in range(7):
        (tmp_path / f"20261203-1200{i:02d}-000000.jpg").write_bytes(JPEG)
    borradas = podar(tmp_path, 3)
    assert len(borradas) == 4
    quedan = sorted(p.name for p in tmp_path.glob("*.jpg"))
    assert quedan[0].startswith("20261203-120004")
    with pytest.raises(ValueError):
        podar(tmp_path, 0)


def test_receptor_con_maximo(tmp_path):
    r = ReceptorConMaximo(tmp_path, 2)
    for _ in range(5):
        r.mensaje("libro/cafe01/camara/foto", JPEG)
    assert len(list((tmp_path / "cafe01").glob("*.jpg"))) == 2


def mascara_con_ruido():
    """ruido.pgm con un umbral bajo (75): cientos de manchas de ruido."""
    img = pgm.leer(REPO / "python/vision/imagenes/ruido.pgm")
    return A.umbralizar(img, 75)


def test_apertura_quita_el_ruido():
    m = mascara_con_ruido()
    antes = A.manchas(m)
    despues = A.manchas(M.apertura(m))
    assert len(antes) > 400 and len(despues) == 4   # solo las formas
    assert all(x.area > 400 for x in despues)


@pytest.mark.skipif(shutil.which("g++") is None, reason="sin g++")
def test_apertura_cpp_igual(tmp_path):
    sol = REPO / "soluciones" / "67-e7-morfologia"
    exe = tmp_path / "arnes"
    subprocess.run(["g++", "-std=c++17", "-O1", "-I", str(sol),
                    str(sol / "arnes.cpp"), "-o", str(exe)], check=True)
    rng = np.random.default_rng(9)
    pruebas = [mascara_con_ruido(),
               np.where(rng.random((40, 57)) > 0.6, 255, 0).astype(np.uint8),
               A.umbralizar(G.formas(), 100)]
    for k, m in enumerate(pruebas):
        ent, sal = tmp_path / f"m{k}.pgm", tmp_path / f"s{k}.pgm"
        pgm.escribir(ent, m)
        subprocess.run([str(exe), str(ent), str(sal)], check=True)
        assert np.array_equal(pgm.leer(sal), M.apertura(m)), k
