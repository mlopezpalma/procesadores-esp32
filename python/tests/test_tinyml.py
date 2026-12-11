"""Pruebas de TinyML (capítulos 68 y 69).

1. Los datos sintéticos se repiten con la misma semilla.
2. La inferencia int8 en NumPy (tinyml/int8.py) da, byte a byte, lo
   mismo que el intérprete de TensorFlow Lite con sus núcleos de
   referencia, sobre 200 entradas fijas de cada modelo.
3. La misma red en C++ (red_int8.h, compilada con g++) da también los
   mismos bytes, y las pruebas que viajan a la placa coinciden.
4. La cabecera de cada proyecto lleva el mismo .tflite que modelos/.
5. Las bandas de vibración en C++ (bandas.h) valen lo mismo que en
   Python.
6. La coma fija de TFLite cumple sus casos límite.
7. FOMO junta celdas vecinas y empareja bien los centros.
8. El programa de captura entiende los bloques de la placa.
9. La parte de PC de la visión (MJPEG, YOLOX y NMS) funciona con datos
   fabricados, sin cámara ni modelo.

No necesitan TensorFlow: usan los archivos que dejó tinyml.entrenar.
"""
from __future__ import annotations

import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from tinyml import capturar, datos, fomo, int8, vision_pc  # noqa: E402

MODELOS = AQUI.parent / "tinyml" / "modelos"
PROY = AQUI.parent.parent / "proyectos"
DESTINO = {"formas": "68a-formas-int8", "objetos": "68d-fomo-objetos",
           "gestos": "69b-gestos-imu", "vibraciones": "69c-vibraciones-anomalias"}
NOMBRES = list(DESTINO)


def test_datos_reproducibles():
    a, ca = datos.formas(12)
    b, cb = datos.formas(12)
    assert np.array_equal(a, b) and np.array_equal(ca, cb)
    assert np.bincount(ca, minlength=4).tolist() == [3, 3, 3, 3]
    g1, _ = datos.gestos(5)
    g2, _ = datos.gestos(5)
    assert np.array_equal(g1, g2) and g1.shape == (5, 64, 6)
    # en reposo la IMU mide ≈ 1 g y casi nada de giro
    reposo = datos._gesto(np.random.default_rng(1), 0)
    assert abs(np.linalg.norm(reposo[:, :3], axis=1).mean() - 1) < 0.05
    assert np.abs(reposo[:, 3:]).mean() < 10


def test_bandas_ven_el_giro_del_motor():
    x = datos.vibraciones(4)
    b = datos.bandas(x)
    assert b.shape == (4, 32)
    # 47,5–49,5 Hz caen en la banda 3 (casillas 13–16, de 50,8 a 62,5 Hz
    # menos media casilla de fuga): la mayor energía está en las bandas 2–3
    assert set(b.argmax(1).tolist()) <= {2, 3}


@pytest.mark.parametrize("nombre", NOMBRES)
def test_int8_numpy_igual_que_tflite(nombre):
    red = int8.Red(MODELOS / f"{nombre}.npz")
    ref = np.load(MODELOS / f"{nombre}_pruebas.npz")
    assert np.array_equal(red.inferir(ref["x"]), ref["y"])


def _compilar(tmp_path, nombre, *extra):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path / f"arnes_{nombre}"
    inc = PROY / DESTINO[nombre] / "include"
    defs = [f"-DMODELO_H=\"modelo_{nombre}.h\"", f"-DRED=red_{nombre}",
            f"-DPRUEBAS_N={nombre}_n_pruebas", f"-DPRUEBAS_ENT={nombre}_prueba_ent",
            f"-DPRUEBAS_SAL={nombre}_prueba_sal"]
    subprocess.run([gpp, "-O2", "-std=c++17", "-Wall", "-Wno-unused-result",
                    f"-I{inc}", *defs, *extra, str(AQUI / "arnes_tinyml.cpp"),
                    "-o", str(exe)], check=True)
    return exe


@pytest.mark.parametrize("nombre", NOMBRES)
def test_cpp_igual_que_tflite(tmp_path, nombre):
    exe = _compilar(tmp_path, nombre)
    ref = np.load(MODELOS / f"{nombre}_pruebas.npz")
    x = ref["x"].reshape(len(ref["x"]), -1)
    texto = f"{len(x)}\n" + "\n".join(" ".join(map(str, f)) for f in x)
    r = subprocess.run([str(exe)], input=texto, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    y = np.loadtxt(io.StringIO(r.stdout), dtype=int).reshape(ref["y"].shape)
    assert np.array_equal(y, ref["y"])


@pytest.mark.parametrize("cabecera, proyectos", [
    ("red_int8.h", list(DESTINO.values())),
    ("autoprueba.h", list(DESTINO.values())),
    ("imu.h", ["69a-captura-imu", "69b-gestos-imu"]),
    ("camara.h", ["68b-personas-tflm", "68c-caras-espdl", "68d-fomo-objetos", "68e-vision-pc"]),
])
def test_cabeceras_copiadas_son_iguales(cabecera, proyectos):
    copias = [(PROY / d / "include" / cabecera).read_bytes() for d in proyectos]
    assert all(c == copias[0] for c in copias)


def test_fomo_cpp_igual_que_python(tmp_path):
    """Rejillas al azar con manchas: los centros de fomo.h y de fomo.py."""
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path / "arnes_fomo"
    subprocess.run([gpp, "-O2", "-std=c++17", "-DFOMO", "-Wno-unused-result",
                    f"-I{PROY / '68d-fomo-objetos' / 'include'}",
                    str(AQUI / "arnes_tinyml.cpp"), "-o", str(exe)], check=True)
    rng = np.random.default_rng(3)
    rejillas = []
    for _ in range(30):
        logit = rng.normal(0, 1, (12, 12, 3))
        logit[..., 0] += 2.5 * (rng.random((12, 12)) > 0.15)
        rejillas.append(int8.softmax(logit).astype(np.float32))
    texto = f"{len(rejillas)}\n" + "\n".join(" ".join(f"{v:.7g}" for v in r.ravel())
                                            for r in rejillas)
    r = subprocess.run([str(exe)], input=texto, capture_output=True, text=True)
    for linea, p in zip(r.stdout.splitlines(), rejillas):
        v = linea.split()
        cpp = sorted((round(float(v[1 + 3 * i]), 2), round(float(v[2 + 3 * i]), 2),
                      int(v[3 + 3 * i])) for i in range(int(v[0])))
        py = sorted((round(x, 2), round(y, 2), c) for x, y, c, _ in fomo.centros(p, 0.5))
        assert cpp == py


@pytest.mark.parametrize("nombre", NOMBRES)
def test_cabecera_lleva_el_mismo_tflite(nombre):
    h = (PROY / DESTINO[nombre] / "include" / f"modelo_{nombre}.h").read_text()
    m = re.search(rf"modelo_{nombre}\[(\d+)\] = {{(.*?)}};", h, re.S)
    datos_h = bytes(int(v) for v in m.group(2).replace("\n", "").split(","))
    assert datos_h == (MODELOS / f"{nombre}.tflite").read_bytes()


def test_bandas_cpp_igual_que_python(tmp_path):
    exe = _compilar(tmp_path, "vibraciones", "-DBANDAS")
    x = np.concatenate([datos.vibraciones(3, averia=a) for a in range(4)])
    texto = f"{len(x)}\n" + "\n".join(" ".join(f"{v:.8g}" for v in f) for f in x)
    r = subprocess.run([str(exe)], input=texto, capture_output=True, text=True)
    b = np.loadtxt(io.StringIO(r.stdout))
    assert np.abs(b - datos.bandas(x)).max() < 2e-3


def test_coma_fija_de_tflite():
    mult, desp = int8.cuantizar_multiplicador(0.5)
    assert (mult, desp) == (1 << 30, 0)
    x = np.array([10, -10, 3, -3, 2**30, -(2**30)])
    # multiplicar por 0,5: los medios suben (1,5 → 2 y −1,5 → −1), porque
    # el empuje negativo de TFLite es 1 − 2³⁰ y no −2³⁰
    assert int8.mbqm(x, mult, desp).tolist() == [5, -5, 2, -1, 2**29, -(2**29)]
    mult, desp = int8.cuantizar_multiplicador(3.0)
    assert int8.mbqm(np.array([7]), mult, desp).tolist() == [21]
    # el único caso que satura: −2³¹ · −2³¹
    assert int(int8._alto_doble(np.array([-(2**31)]), -(2**31))[0]) == 2**31 - 1
    assert int8.cuantizar_multiplicador(0.0) == (0, 0)


def test_fomo_junta_celdas_y_empareja():
    p = np.zeros((12, 12, 3))
    p[..., 0] = 1
    for (i, j, c) in ((2, 2, 1), (2, 3, 1), (8, 8, 2)):
        p[i, j] = 0
        p[i, j, c] = 0.9
    cs = fomo.centros(p, 0.5)
    assert len(cs) == 2
    (x1, y1, c1, _), (x2, y2, c2, _) = sorted(cs, key=lambda t: t[1])
    assert (x1, y1, c1) == (24.0, 20.0, 1) and (x2, y2, c2) == (68.0, 68.0, 2)
    vp, fp, fn = fomo.emparejar(cs, [(25, 21, 1), (70, 70, 1), (10, 90, 2)])
    assert (vp, fp, fn) == (1, 1, 2)


def test_captura_lee_los_bloques():
    lineas = ["basura", "VENTANA 3 6", "0.01,0.02,1.00,0.5,0.1,-0.2",
              "0.02,0.01,0.99,0.4,0.0,-0.1", "0.00,0.00,1.01,0.3,0.1,0.0", "FIN",
              "VENTANA 2 6", "1,2,3"]
    bloques = list(capturar.bloques(iter(lineas)))
    assert len(bloques) == 1 and bloques[0].shape == (3, 6)
    salida = io.StringIO()
    capturar.guardar(salida, "giro", bloques[0])
    fila = salida.getvalue().strip().split(",")
    assert fila[0] == "giro" and len(fila) == 1 + 18


def test_mjpeg_separa_las_imagenes():
    jpeg = [b"\xff\xd8" + bytes([k]) * 50 + b"\xff\xd9" for k in range(3)]
    flujo = b"".join(b"--frontera\r\nContent-Type: image/jpeg\r\n\r\n" + j + b"\r\n"
                     for j in jpeg)
    trozos = [flujo[i:i + 37] for i in range(0, len(flujo), 37)]
    assert list(vision_pc.imagenes_mjpeg(iter(trozos))) == jpeg


def test_yolox_decodifica_y_suprime():
    n = sum((640 // s) ** 2 for s in (8, 16, 32))
    salida = np.full((n, 85), -10.0, np.float32)
    salida[:, 4] = 0
    # una caja en la celda (5, 10) del paso 8: centro (10,5+0,5)·8
    k = 5 * 80 + 10
    salida[k, :4] = [0.5, 0.5, np.log(4), np.log(2)]
    salida[k, 4] = 0.9
    salida[k, 5 + 0] = 0.95                    # «persona»
    salida[k + 1] = salida[k]                  # casi la misma caja, al lado
    salida[k + 1, 0] = 0.6
    salida[k + 1, 4] = 0.8
    cajas = vision_pc.decodificar_yolox(salida, umbral=0.5)
    cajas = vision_pc.nms(cajas, 0.45)
    assert len(cajas) == 1
    x0, y0, x1, y1, p, c = cajas[0]
    assert c == 0 and abs(p - 0.855) < 1e-6
    assert (x0, y0, x1, y1) == pytest.approx((84 - 16, 44 - 8, 84 + 16, 44 + 8))


def test_metricas_guardadas_son_coherentes():
    for nombre in ("formas", "gestos"):
        info = json.loads((MODELOS / f"{nombre}.json").read_text())
        m = np.array(info["confusion"])
        assert m.sum() == info["n_prueba"]
        assert abs(np.trace(m) / m.sum() - info["precision_int8"]) < 1e-9
        assert info["coinciden_int8py"] == info["n_ref"]
    v = json.loads((MODELOS / "vibraciones.json").read_text())
    assert 0 <= v["falsas_alarmas"] < 0.05


def test_enviar_imagen_trama_y_respuesta():
    from tinyml import enviar_imagen
    img, _ = datos.formas(1)
    t = enviar_imagen.trama(img[0])
    assert len(t) == 1025 and t[:1] == b"i" and t[1:] == img[0].tobytes()
    assert enviar_imagen.respuesta("CLASE cruz 97.3\r\n") == ("cruz", 97.3)
    assert enviar_imagen.respuesta("ERROR 512 bytes") is None
