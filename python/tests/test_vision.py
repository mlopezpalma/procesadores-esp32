"""Pruebas de la visión artificial clásica (capítulo 67).

1. vision.h (proyecto 67a), compilado con g++, da exactamente lo mismo
   que python/vision/algoritmos.py en las imágenes de imagenes/ y en
   otras generadas al vuelo con semillas distintas: histograma, Otsu,
   umbral, media 3x3, Sobel, diferencia, manchas, color y línea.
2. Otsu coincide con la búsqueda exhaustiva de la varianza entre
   clases y cumple sus casos límite.
3. Sobel y la media dan los valores calculados a mano en un escalón.
4. Las manchas coinciden con scipy.ndimage.label.
5. quirc (copia del proyecto 67f), compilado con gcc, lee los QR de
   prueba igual que OpenCV.
6. Las imágenes guardadas se rehacen idénticas con generar_imagenes.py.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from vision import algoritmos as A  # noqa: E402
from vision import generar_imagenes as G  # noqa: E402
from vision import pgm  # noqa: E402

REPO = AQUI.parent.parent
VISION_H = REPO / "proyectos" / "67a-histograma-otsu" / "include"
QUIRC = REPO / "proyectos" / "67f-lector-qr" / "lib" / "quirc"
IMAGENES = AQUI.parent / "vision" / "imagenes"
GRISES = sorted(p for p in IMAGENES.glob("*.pgm"))
sin_gpp = pytest.mark.skipif(shutil.which("g++") is None, reason="sin g++")


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    if shutil.which("g++") is None:
        pytest.skip("sin g++")
    exe = tmp_path_factory.mktemp("arnes") / "arnes_vision"
    subprocess.run(["g++", "-std=c++17", "-O1", "-I", str(VISION_H),
                    str(AQUI / "arnes_vision.cpp"), "-o", str(exe)],
                   check=True)

    def correr(*args) -> str:
        return subprocess.run([str(exe), *map(str, args)], check=True,
                              capture_output=True, text=True).stdout
    return correr


def al_vuelo(tmp_path) -> list[Path]:
    """Imágenes nuevas: formas con ruido de otras semillas y ruido puro."""
    rutas = []
    for semilla in (21, 22, 23):
        r = tmp_path / f"vuelo{semilla}.pgm"
        pgm.escribir(r, G.con_ruido(G.formas(), 10 + semilla, semilla))
        rutas.append(r)
    r = tmp_path / "ruido_puro.pgm"
    pgm.escribir(r, np.random.default_rng(4).integers(0, 256, (90, 130),
                                                      dtype=np.uint8))
    return rutas + [r]


def test_hay_imagenes_guardadas():
    nombres = {p.name for p in IMAGENES.iterdir()}
    for n in ("formas.pgm", "ruido.pgm", "texto.pgm", "bimodal.pgm",
              "qr.pgm", "linea_curva.pgm", "color.ppm"):
        assert n in nombres


def test_imagenes_reproducibles():
    # texto.pgm depende de la fuente de Pillow: se comprueba aparte.
    for nombre, img in G.todas().items():
        if nombre != "texto.pgm":
            assert np.array_equal(pgm.leer(IMAGENES / nombre), img), nombre


def test_pgm_ida_y_vuelta(tmp_path):
    img = np.arange(35, dtype=np.uint8).reshape(5, 7)
    pgm.escribir(tmp_path / "a.pgm", img)
    assert np.array_equal(pgm.leer(tmp_path / "a.pgm"), img)


def test_histograma_y_otsu_iguales(arnes, tmp_path):
    for ruta in GRISES + al_vuelo(tmp_path):
        img = pgm.leer(ruta)
        lineas = arnes("hist", ruta).split("\n")
        h_cpp = np.array(lineas[0].split(), dtype=np.int64)
        h_py = A.histograma(img)
        assert np.array_equal(h_cpp, h_py), ruta.name
        assert int(lineas[1]) == A.umbral_otsu(h_py), ruta.name


@pytest.mark.parametrize("orden", ["media", "sobel", "umbral"])
def test_filtros_iguales(arnes, tmp_path, orden):
    for ruta in GRISES + al_vuelo(tmp_path):
        img = pgm.leer(ruta)
        sal = tmp_path / "sal.pgm"
        if orden == "umbral":
            t = A.umbral_otsu(A.histograma(img))
            arnes("umbral", ruta, t, sal)
            esperado = A.umbralizar(img, t)
        elif orden == "media":
            arnes("media", ruta, sal)
            esperado = A.media3x3(img)
        else:
            arnes("sobel", ruta, sal)
            esperado = A.sobel(img)
        assert np.array_equal(pgm.leer(sal), esperado), (orden, ruta.name)


def test_otsu_es_el_maximo_exhaustivo():
    for ruta in GRISES:
        h = A.histograma(pgm.leer(ruta)).astype(float)
        n, k = h.sum(), np.arange(256)
        mejor, t_mejor = -1.0, 0
        for t in range(255):                 # definición de libro
            w0, w1 = h[:t + 1].sum() / n, h[t + 1:].sum() / n
            if w0 == 0 or w1 == 0:
                continue
            mu0 = (k[:t + 1] * h[:t + 1]).sum() / n / w0
            mu1 = (k[t + 1:] * h[t + 1:]).sum() / n / w1
            v = w0 * w1 * (mu0 - mu1) ** 2
            if v > mejor * (1 + 1e-12):
                mejor, t_mejor = v, t
        assert A.umbral_otsu(A.histograma(pgm.leer(ruta))) == t_mejor


def test_otsu_casos_limite():
    assert A.umbral_otsu(A.histograma(np.full((4, 4), 77, np.uint8))) == 0
    dos = np.array([[10, 10, 200, 200]], np.uint8)
    t = A.umbral_otsu(A.histograma(dos))
    assert 10 <= t < 200                     # separa los dos niveles
    t = A.umbral_otsu(A.histograma(pgm.leer(IMAGENES / "bimodal.pgm")))
    assert 70 < t < 170                      # entre cinta y pieza


def test_sobel_y_media_en_un_escalon():
    img = np.zeros((5, 6), np.uint8)
    img[:, 3:] = 40                           # escalón vertical de 40
    s = A.sobel(img)
    assert s[2, 2] == 160 and s[2, 3] == 160  # 4 × 40: pesos 1, 2, 1
    assert s[2, 1] == 0 and s[0, 2] == 0      # lejos del escalón y borde
    m = A.media3x3(img)
    assert m[2, 2] == (3 * 40 + 4) // 9 and m[2, 3] == (6 * 40 + 4) // 9
    img[:, 3:] = 100                          # 4 × 100 se satura
    assert A.sobel(img)[2, 2] == 255


def lineas_manchas(texto: str) -> list[tuple[int, ...]]:
    filas = texto.strip().split("\n")
    n = int(filas[0])
    return [tuple(map(int, f.split())) for f in filas[1:1 + n]]


def tupla(m: A.Mancha) -> tuple[int, ...]:
    return (m.area, m.xmin, m.ymin, m.xmax, m.ymax, m.suma_x, m.suma_y)


def test_manchas_iguales(arnes, tmp_path):
    for ruta in GRISES + al_vuelo(tmp_path):
        img = pgm.leer(ruta)
        t = A.umbral_otsu(A.histograma(img))
        for area_min in (1, 25):
            cpp = lineas_manchas(arnes("manchas", ruta, t, area_min))
            py = [tupla(m) for m in A.manchas(A.umbralizar(img, t),
                                               area_min)]
            assert cpp == py, (ruta.name, area_min)


def test_manchas_de_formas_y_centroides():
    img = pgm.leer(IMAGENES / "formas.pgm")
    m = A.manchas(A.umbralizar(img, 100))
    assert len(m) == 5                        # círculo, rectángulos, etc.
    rect = [x for x in m if (x.xmin, x.ymin) == (12, 14)][0]
    assert rect.area == 41 * 35               # 12..52 × 14..48
    assert rect.centroide == (32.0, 31.0)     # centro exacto


def test_manchas_igual_que_scipy():
    ndimage = pytest.importorskip("scipy.ndimage")
    for ruta in GRISES:
        img = pgm.leer(ruta)
        mascara = A.umbralizar(img, A.umbral_otsu(A.histograma(img)))
        etiquetas, n = ndimage.label(mascara > 0)   # conectividad 4
        areas = sorted(np.bincount(etiquetas.ravel())[1:].tolist())
        assert areas == sorted(m.area for m in A.manchas(mascara)), ruta


def test_diferencia_igual_y_movimiento(arnes, tmp_path):
    a, b = IMAGENES / "movimiento_a.pgm", IMAGENES / "movimiento_b.pgm"
    sal = tmp_path / "dif.pgm"
    cambios = int(arnes("dif", a, b, 25, sal))
    masc, n = A.diferencia(pgm.leer(a), pgm.leer(b), 25)
    assert cambios == n and np.array_equal(pgm.leer(sal), masc)
    grandes = A.manchas(masc, 20)
    assert len(grandes) == 2                  # sitio que deja y que ocupa
    assert all(30 <= m.ymin and m.ymax <= 54 for m in grandes)
    quieto, n0 = A.diferencia(pgm.leer(a), pgm.leer(a), 25)
    assert n0 == 0


def test_color_igual(arnes):
    ruta = IMAGENES / "color.ppm"
    for rango in ((340, 20, 120, 80), (200, 260, 100, 80)):
        salida = arnes("color", ruta, *rango, 1).strip().split("\n")
        rgb565 = A.rgb_a_rgb565(pgm.leer(ruta))
        masc, cuenta = A.mascara_color(rgb565, *rango)
        assert int(salida[0]) == cuenta
        cpp = lineas_manchas("\n".join(salida[1:]))
        assert cpp == [tupla(m) for m in A.manchas(masc)]


def test_color_encuentra_la_pelota():
    rgb565 = A.rgb_a_rgb565(pgm.leer(IMAGENES / "color.ppm"))
    masc, _ = A.mascara_color(rgb565, 340, 20, 120, 80)
    mayor = max(A.manchas(masc), key=lambda m: m.area)
    cx, cy = mayor.centroide
    assert abs(cx - 115) < 1 and abs(cy - 50) < 1   # centro del círculo
    azul, _ = A.mascara_color(rgb565, 200, 260, 100, 80)
    assert max(A.manchas(azul), key=lambda m: m.area).xmin == 20


def test_hsv_casos():
    rgb = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255], [9, 9, 9],
                     [255, 0, 10]]], np.uint8)
    h, s, v = A.a_hsv(rgb)
    assert h.tolist() == [[0, 120, 240, 0, 357]]   # 357,6 truncado
    assert s.tolist()[0][:4] == [255, 255, 255, 0]


def test_rgb565_ida_y_vuelta():
    rgb = np.array([[[255, 255, 255], [0, 0, 0], [248, 252, 248]]],
                   np.uint8)
    assert np.array_equal(A.rgb565_a_rgb(A.rgb_a_rgb565(rgb)),
                          [[[255, 255, 255], [0, 0, 0], [255, 255, 255]]])


def test_linea_igual_y_con_sentido(arnes):
    for nombre in ("linea_recta", "linea_curva", "linea_ninguna"):
        ruta = IMAGENES / f"{nombre}.pgm"
        img = pgm.leer(ruta)
        cpp = [l.split() for l in arnes("linea", ruta, 60, 3, 100)
               .strip().split("\n")]
        py = A.bandas_linea(img, 60, 3, 100)
        for (c, s, e), (cp, sp) in zip(cpp, py):
            assert (int(c), int(s)) == (cp, sp)
            assert float(e) == pytest.approx(A.error_banda(cp, sp, 160),
                                             abs=1e-5)
    recta = A.bandas_linea(pgm.leer(IMAGENES / "linea_recta.pgm"), 60, 3,
                           100)
    e = A.error_banda(*recta[0], 160)
    assert e == pytest.approx((2 * 100 - 159) / 159, abs=0.02)  # x ≈ 100
    nada = A.bandas_linea(pgm.leer(IMAGENES / "linea_ninguna.pgm"), 60, 3,
                          100)
    assert all(c == 0 for c, _ in nada)


@pytest.fixture(scope="module")
def lector_qr(tmp_path_factory):
    if shutil.which("gcc") is None:
        pytest.skip("sin gcc")
    exe = tmp_path_factory.mktemp("qr") / "arnes_qr"
    subprocess.run(["gcc", "-O1", "-I", str(QUIRC), str(AQUI / "arnes_qr.c"),
                    *map(str, sorted(QUIRC.glob("*.c"))), "-lm", "-o",
                    str(exe)], check=True)
    return lambda ruta: subprocess.run([str(exe), str(ruta)], check=True,
                                       capture_output=True,
                                       text=True).stdout.split("\n")


@pytest.mark.parametrize("nombre", ["qr.pgm", "qr_girado.pgm"])
def test_quirc_lee_el_qr(lector_qr, nombre):
    salida = lector_qr(IMAGENES / nombre)
    assert salida[0] == "1"
    version, texto = salida[1].split(" ", 1)
    assert texto == G.URL_QR and int(version) >= 1


def test_quirc_sin_qr(lector_qr):
    assert lector_qr(IMAGENES / "formas.pgm")[0] == "0"


def test_opencv_lee_lo_mismo():
    cv2 = pytest.importorskip("cv2")
    for nombre in ("qr.pgm", "qr_girado.pgm"):
        texto, _, _ = cv2.QRCodeDetector().detectAndDecode(
            pgm.leer(IMAGENES / nombre))
        assert texto == G.URL_QR


def test_copias_de_vision_h_iguales():
    canon = (VISION_H / "vision.h").read_bytes()
    copias = list((REPO / "proyectos").glob("67*/include/vision.h"))
    assert len(copias) >= 5
    for c in copias:
        assert c.read_bytes() == canon, c
