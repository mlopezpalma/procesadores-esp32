"""Pruebas de los programas de cámara (capítulo 66).

1. Los pines de placa_camara.h coinciden con camera_pins.h del núcleo
   3.3.13 para las tres placas, y las copias de las cabeceras comunes
   de los proyectos 66x y 67x son idénticas.
2. mjpeg.py separa los JPEG de un flujo como el que envía la placa,
   también servido por un servidor HTTP local.
3. recibir_fotos.py guarda las fotos que llegan por un Mosquitto local
   y rechaza lo que no es JPEG.
4. timelapse.py monta un vídeo con tantas imágenes como fotos.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import io
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from PIL import Image

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from camara import mjpeg, recibir_fotos as R  # noqa: E402
from mqtt import broker_local  # noqa: E402

REPO = AQUI.parent.parent
PROY = REPO / "proyectos"
PINES_NUCLEO = (Path.home() / ".platformio/packages/framework-arduinoespressif32"
                "/libraries/ESP32/examples/Camera/CameraWebServer/camera_pins.h")
FRONTERA = "123456789000000000000987654321"


def jpeg(color=(200, 30, 30), tam=(64, 48)) -> bytes:
    b = io.BytesIO()
    Image.new("RGB", tam, color).save(b, "JPEG", quality=80)
    return b.getvalue()


def stream_como_la_placa(fotos: list[bytes]) -> bytes:
    """Lo mismo que escribe servidor_mjpeg.h, parte a parte."""
    s = b""
    for f in fotos:
        s += (f"\r\n--{FRONTERA}\r\nContent-Type: image/jpeg\r\n"
              f"Content-Length: {len(f)}\r\n\r\n").encode() + f
    return s


# ---------- 1. pines y copias ----------
def pines_de_modelo(texto: str, modelo: str) -> dict[str, int]:
    bloque = texto.split(f"defined(CAMERA_MODEL_{modelo})", 1)[1]
    bloque = bloque.split("#elif", 1)[0]
    return {m.group(1): int(m.group(2)) for m in
            re.finditer(r"#define (\w+)_GPIO_NUM\s+(-?\d+)", bloque)}


def pines_del_libro(texto: str, rama: str) -> dict[str, int]:
    bloque = texto.split(rama, 1)[1].split("#elif", 1)[0].split("#else")[0]
    v = {m.group(1): int(m.group(2)) for m in
         re.finditer(r"CAM_(\w+) = (-?\d+)", bloque)}
    d = [int(x) for x in re.search(r"CAM_D\[8\] = \{([^}]*)\}",
                                   bloque).group(1).split(",")]
    res = {"PWDN": v["PWDN"], "RESET": v["RESET"], "XCLK": v["XCLK"],
           "SIOD": v["SIOD"], "SIOC": v["SIOC"], "VSYNC": v["VSYNC"],
           "HREF": v["HREF"], "PCLK": v["PCLK"]}
    res.update({f"Y{k + 2}": d[k] for k in range(8)})   # D0 = Y2
    return res


@pytest.mark.skipif(not PINES_NUCLEO.exists(), reason="sin el núcleo")
@pytest.mark.parametrize("modelo,rama", [
    ("AI_THINKER", "#if CONFIG_IDF_TARGET_ESP32\n"),
    ("ESP32S3_EYE", "defined(PLACA_S3_EYE)\n"),
    ("XIAO_ESP32S3", "#elif CONFIG_IDF_TARGET_ESP32S3\n")])
def test_pines_iguales_que_el_nucleo(modelo, rama):
    nucleo = pines_de_modelo(PINES_NUCLEO.read_text(), modelo)
    libro = pines_del_libro(
        (PROY / "66a-foto-sd/include/placa_camara.h").read_text(), rama)
    nucleo.pop("LED", None)
    assert libro == nucleo


@pytest.mark.parametrize("cabecera,minimo", [
    ("placa_camara.h", 11), ("tarjeta_sd.h", 3), ("red.h", 4)])
def test_copias_comunes_iguales(cabecera, minimo):
    copias = sorted(PROY.glob(f"6[67]*/include/{cabecera}"))
    assert len(copias) >= minimo
    for c in copias[1:]:
        assert c.read_bytes() == copias[0].read_bytes(), c


# ---------- 2. MJPEG ----------
def test_mjpeg_separa_las_partes():
    fotos = [jpeg((i * 40, 0, 0)) for i in range(5)]
    flujo = io.BytesIO(stream_como_la_placa(fotos))
    assert list(mjpeg.partes(flujo, FRONTERA.encode())) == fotos


def test_mjpeg_frontera_y_corte():
    tipo = f"multipart/x-mixed-replace;boundary={FRONTERA}"
    assert mjpeg.frontera_de(tipo) == FRONTERA.encode()
    assert mjpeg.frontera_de('multipart/x-mixed-replace; boundary="f"') == b"f"
    cortado = stream_como_la_placa([jpeg()])[:-10]   # conexión caída
    assert list(mjpeg.partes(io.BytesIO(cortado), FRONTERA.encode())) == []
    with pytest.raises(ValueError):
        mjpeg.frontera_de("image/jpeg")


def test_mjpeg_por_http():
    fotos = [jpeg((0, i * 50, 0)) for i in range(4)]

    class Placa(BaseHTTPRequestHandler):
        def do_GET(self):                      # noqa: N802
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace;"
                             f"boundary={FRONTERA}")
            self.end_headers()
            self.wfile.write(stream_como_la_placa(fotos))

        def log_message(self, *a):             # silencio
            pass

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Placa)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{srv.server_address[1]}/stream"
        assert list(mjpeg.abrir(url)) == fotos
    finally:
        srv.shutdown()


def test_medidor_de_fps():
    pytest.importorskip("cv2")
    from camara.ver_stream import Medidor
    m = Medidor()
    m.t0 = 0.0
    for k in range(10):
        m.suma(5000, ahora=0.1 * k)
    m.suma(5000, ahora=1.0)                  # 11 fotogramas en 1 s
    assert m.fps == pytest.approx(11.0) and m.kbs == pytest.approx(55.0)


# ---------- 3. fotos por MQTT ----------
def test_receptor_sin_red(tmp_path):
    r = R.Receptor(tmp_path)
    foto = jpeg()
    ruta = r.mensaje("libro/a1b2c3/camara/foto", foto)
    assert ruta.parent.name == "a1b2c3" and ruta.read_bytes() == foto
    assert r.mensaje("libro/a1b2c3/camara/foto", b"hola") is None
    r.mensaje("libro/a1b2c3/camara/info", b'{"bytes": 10, "ancho": 640}')
    assert r.info["a1b2c3"]["ancho"] == 640


@pytest.mark.skipif(not broker_local.disponible(), reason="sin mosquitto")
def test_fotos_por_mosquitto(tmp_path):
    import paho.mqtt.client as mqtt
    fotos = [jpeg((10 * i, 100, 200), (320, 240)) for i in range(3)]
    with broker_local.BrokerLocal() as b:
        receptor = R.Receptor(tmp_path)
        cliente = R.conectar("127.0.0.1", b.puerto, receptor)
        cliente.loop_start()
        placa = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        placa.connect("127.0.0.1", b.puerto)
        placa.loop_start()
        time.sleep(0.5)                         # suscripción hecha
        for f in fotos:
            placa.publish("libro/cafe01/camara/foto", f, qos=1).wait_for_publish()
        placa.publish("libro/cafe01/camara/foto", b"no es jpeg", qos=1)
        fin = time.monotonic() + 5
        while len(receptor.guardadas) < 3 and time.monotonic() < fin:
            time.sleep(0.05)
        placa.loop_stop()
        cliente.loop_stop()
    assert [p.read_bytes() for p in receptor.guardadas] == fotos


# ---------- 4. time-lapse ----------
def test_timelapse_monta_el_video(tmp_path):
    cv2 = pytest.importorskip("cv2")
    from camara.timelapse import montar
    for i in range(6):
        (tmp_path / f"{i:05d}.jpg").write_bytes(jpeg((40 * i, 0, 0), (160, 120)))
    (tmp_path / "00006.jpg").write_bytes(b"\xff\xd8roto")   # foto dañada
    salida = tmp_path / "lapso.avi"
    assert montar(tmp_path, salida, 10) == 6
    cap = cv2.VideoCapture(str(salida))
    n = 0
    while cap.read()[0]:
        n += 1
    assert n == 6
