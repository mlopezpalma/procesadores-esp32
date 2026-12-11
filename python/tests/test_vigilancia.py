"""Pruebas de la cámara inteligente (capítulo 76).

1. decision.h, imagen.h, retencion.h y protocolo.h (proyecto 76a),
   compilados con g++, dan lo mismo que sus espejos de Python.
2. La decisión: un falso positivo suelto no dispara, la histéresis
   mantiene el evento, el límite de fotos y el modo privado.
3. Las zonas de privacidad tapan lo que deben y la reducción a 96 × 96
   hace la media de bloques de 2 y 3 píxeles.
4. La retención: fechas, caducidad y nombres que no son fechas.
5. El protocolo: los temas de C++, Python y la web coinciden y el
   descubrimiento de Home Assistant que arma avisos.cpp es el mismo
   que el de Python.
6. El presupuesto: latencia, falsas alarmas (Markov frente a la
   aproximación y a la simulación) y almacenamiento.
7. La cámara simulada atraviesa un Mosquitto local y el modelo de la
   aplicación de escritorio guarda sus fotos y las purga.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mqtt.broker_local import BrokerLocal, disponible  # noqa: E402
from vigilancia import decision as D  # noqa: E402
from vigilancia import imagen as I  # noqa: E402
from vigilancia import presupuesto as PR  # noqa: E402
from vigilancia import protocolo as P  # noqa: E402
from vigilancia import retencion as R  # noqa: E402

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
FIRMWARE = REPO / "proyectos" / "76a-camara-inteligente" / "src"


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("arnes75") / "arnes_vigilancia"
    subprocess.run([gpp, "-O2", "-std=c++17", "-I", str(FIRMWARE),
                    str(AQUI / "arnes_vigilancia.cpp"), "-o", str(exe)],
                   check=True)
    return exe


def _correr(exe, modo, texto):
    r = subprocess.run([str(exe), modo], input=texto,
                       capture_output=True, text=True, check=True)
    return r.stdout.split("\n")[:-1]


# ---------------------------------------------------------- 1. C++ = Python
def test_decision_cpp_igual_que_python(arnes):
    rng = np.random.default_rng(75)
    d = D.Decision()
    lineas, esperado, t = [], [], 0
    persona = False
    for _ in range(5000):
        t += int(rng.choice([200, 200, 200, 400]))
        if rng.random() < 0.02:
            persona = not persona
        p = float(np.float32(round(float(np.clip(
            rng.normal(0.8 if persona else 0.15, 0.2), 0, 1)), 2)))
        armada = bool(rng.random() > 0.005)
        privada = bool(rng.random() < 0.003)
        a = d.paso(D.Entrada(t, p, armada, privada))
        esperado.append(f"{a} {d.evento} {d.fotos}")
        lineas.append(f"{t} {p} {int(armada)} {int(privada)}")
    cpp = _correr(arnes, "decision", "\n".join(lineas) + "\n")
    assert cpp == esperado
    assert d.evento > 20                      # se han dado muchos casos
    assert any(int(x.split()[0]) & D.FIN for x in esperado)


def test_imagen_cpp_igual_que_python(arnes):
    rng = np.random.default_rng(1)
    img = rng.integers(0, 256, (240, 320), dtype=np.uint8)
    zonas = [(0, 0, 320, 40), (260, 40, 60, 80), (300, 230, 50, 50)]
    ent = f"320 240 {len(zonas)}\n" + "\n".join(
        " ".join(map(str, z)) for z in zonas) + "\n" + \
        "\n".join(map(str, img.ravel())) + "\n"
    cpp = _correr(arnes, "imagen", ent)
    py = img.copy()
    assert int(cpp[0]) == I.enmascarar(py, zonas)
    red = I.reducir(py)
    assert [int(x) for x in cpp[1:]] == red.ravel().tolist()


def test_retencion_cpp_igual_que_python(arnes):
    nombres = ["20261203", "20261125", "20261126", "19700101",
               "20240229", "20260431", "2026120", "fotos", "20261303",
               "20261200", "2026120a", "00000301"]
    hoy = R.dias_desde_civil(2026, 12, 3)
    ent = "\n".join(f"{n} {hoy} 7" for n in nombres) + "\n"
    cpp = _correr(arnes, "retencion", ent)
    py = [f"{R.dias_de_carpeta(n)} {int(R.caducada(n, hoy, 7))}"
          for n in nombres]
    assert cpp == py


def test_json_de_evento_igual(arnes):
    casos = [(1, "inicio", 1764770000, 0.87, 1, 0),
             (12, "fin", 0, 0.125, 5, 37), (3, "fin", 5, 0.995, 2, 1)]
    ent = "\n".join(" ".join(map(str, c)) for c in casos) + "\n"
    cpp = _correr(arnes, "json", ent)
    py = [P.evento_json(P.Evento(e, tp, t, float(np.float32(p)), f, d))
          for e, tp, t, p, f, d in casos]
    assert cpp == py
    assert P.leer_evento(cpp[1]).dur_s == 37


# ------------------------------------------------------------ 2. decisión
def test_falso_positivo_suelto_no_dispara():
    assert D.recorrer([0.1, 0.9, 0.1, 0.1, 0.9, 0.1, 0.1, 0.1]) == []
    # tres de cinco sí: 0,9 · 0,1 · 0,9 · 0,9 → INICIO en el cuarto
    r = D.recorrer([0.9, 0.1, 0.9, 0.9, 0.1])
    assert r == [(600, D.INICIO | D.FOTO)]


def test_histeresis_y_fin_a_los_5_s():
    # 3 altos, después 0,5 (entre umbrales) 4 s y luego nada
    ps = [0.9] * 3 + [0.5] * 20 + [0.1] * 30
    r = D.recorrer(ps)
    assert r[0] == (400, D.INICIO | D.FOTO)
    fin = [t for t, a in r if a & D.FIN]
    # la última imagen con p ≥ 0,4 es la de t = 4400 ms
    assert fin == [4400 + 5000]


def test_fotos_cada_2_s_y_como_mucho_cinco():
    d = D.Decision()
    fotos = [t for t in range(0, 30000, 200)
             if d.paso(D.Entrada(t, 0.9)) & D.FOTO]
    assert fotos == [400, 2400, 4400, 6400, 8400]
    assert d.fotos == 5 and d.activo


def test_privado_y_desarmada_cierran_el_evento():
    d = D.Decision()
    for t in (0, 200, 400):
        d.paso(D.Entrada(t, 0.95))
    assert d.activo
    assert d.paso(D.Entrada(600, 0.95, privada=True)) == D.FIN
    assert d.paso(D.Entrada(800, 0.95, privada=True)) == D.NADA
    # al volver, la ventana empieza vacía: hacen falta tres otra vez
    assert d.paso(D.Entrada(1000, 0.95)) == D.NADA
    assert d.paso(D.Entrada(1200, 0.95)) == D.NADA
    assert d.paso(D.Entrada(1400, 0.95)) == D.INICIO | D.FOTO
    assert d.paso(D.Entrada(1600, 0.95, armada=False)) == D.FIN


# ------------------------------------------------------- 3. zonas y reducción
def test_zonas_recortadas_y_solapadas():
    img = np.full((240, 320), 200, dtype=np.uint8)
    n = I.enmascarar(img, [(0, 0, 10, 10), (5, 5, 10, 10),
                           (315, 235, 20, 20)])
    assert n == 100 + 100 - 25 + 25
    assert img[0, 0] == 0 and img[239, 319] == 0 and img[20, 20] == 200


def test_reduccion_por_bloques():
    assert sorted(set(I.tamanos_de_bloque(240, 96))) == [2, 3]
    assert sum(I.tamanos_de_bloque(240, 96)) == 240
    img = np.zeros((240, 320), dtype=np.uint8)
    img[:, 160:] = 255                     # mitad derecha blanca
    red = I.reducir(img)
    assert red.shape == (96, 96)
    assert red[:, :48].max() == 0 and red[:, 48:].min() == 255
    # una imagen uniforme sigue uniforme
    assert np.all(I.reducir(np.full((240, 320), 77, np.uint8)) == 77)


# ------------------------------------------------------------ 4. retención
def test_retencion_contra_datetime():
    base = dt.date(1970, 1, 1)
    for d in (dt.date(2026, 12, 3), dt.date(2024, 2, 29),
              dt.date(2000, 3, 1), dt.date(1999, 12, 31)):
        assert R.dias_desde_civil(d.year, d.month, d.day) == \
            (d - base).days
    hoy = R.dias_desde_civil(2026, 12, 3)
    assert not R.caducada("20261126", hoy, 7)   # 7 días: se queda
    assert R.caducada("20261125", hoy, 7)       # 8 días: se borra
    assert not R.caducada("fotos", hoy, 0)      # nunca se toca
    assert R.dias_de_carpeta("20260431") == \
        R.dias_desde_civil(2026, 5, 1)          # como la placa


# ----------------------------------------------------------- 5. protocolo
def test_temas_iguales_en_cpp_python_y_web():
    h = (FIRMWARE / "protocolo.h").read_text(encoding="utf-8")
    cpp = dict(re.findall(r'constexpr char (\w+)\[\] = "([^"]*)"', h))
    assert cpp["RAIZ"] == P.RAIZ and cpp["SERVICIO"] == P.SERVICIO
    for k in ("T_DISPONIBLE", "T_ESTADO", "T_EVENTO", "T_FOTO",
              "T_ORDEN"):
        assert cpp[k] == getattr(P, k)
    js = (REPO / "web" / "vigilancia" / "vigilancia.js").read_text(
        encoding="utf-8")
    subs = re.search(r"SUBTEMAS = \[([^\]]*)\]", js).group(1)
    assert {"/" + s for s in re.findall(r'"(\w+)"', subs)} == {
        cpp[k] for k in cpp if k.startswith("T_")}


def _cadena_cpp(expr: str, valores: dict) -> str:
    """Evalúa una suma de literales e identificadores de C++."""
    salida = []
    for lit, ident in re.findall(r'"((?:\\.|[^"\\])*)"|(\w+)', expr):
        if ident:
            salida.append(valores[ident])
        else:
            salida.append(lit.replace('\\"', '"'))
    return "".join(salida)


def test_descubrimiento_de_avisos_cpp_igual_que_python():
    src = (FIRMWARE / "avisos.cpp").read_text(encoding="utf-8")
    expr = re.search(r'String u = "vig_" \+ id, c = (.*?);\n', src,
                     re.S).group(1)
    ident = "a1b2c3"
    b = P.base(ident)
    val = {"id": ident, "u": "vig_" + ident, "tDisp": b + P.T_DISPONIBLE,
           "tEstado": b + P.T_ESTADO, "tFoto": b + P.T_FOTO,
           "tOrden": b + P.T_ORDEN}
    carga_cpp = json.loads(_cadena_cpp(expr, val))
    tema, carga_py = P.descubrimiento(ident)
    assert carga_cpp == carga_py
    assert tema == "homeassistant/device/vig_a1b2c3/config"
    largo = P.expandir(carga_py)
    assert largo["device"]["identifiers"] == ["vig_a1b2c3"]
    assert largo["origin"]["name"]
    for nombre, c in largo["components"].items():
        assert c["platform"] in ("binary_sensor", "camera", "switch")
        assert c["unique_id"].startswith("vig_a1b2c3_")
    usadas = set(re.findall(r'\\"(\w+)\\":', expr))
    assert usadas - {"name", "qos", "persona", "foto", "armada"} <= \
        set(P.ABREVIATURAS)


# ---------------------------------------------------------- 6. presupuesto
def test_latencia_y_ocupacion_a_mano():
    par = D.Parametros()
    # k = 3: dos periodos de 200 ms más un ciclo de 60 ms = 460 ms
    assert PR.latencia_inicio_ms(par, 200, 60) == (460, 660)
    assert PR.ocupacion(200, 60) == pytest.approx(0.3)
    assert PR.fotos_por_evento(par, 7) == 4      # 0, 2, 4 y 6 s
    assert PR.fotos_por_evento(par, 60) == 5


def test_falsas_alarmas_markov_aproximacion_y_simulacion():
    # k = n = 1: cada falso positivo es un evento
    assert PR.tasa_falsas(0.01, 1, 1) == pytest.approx(0.01)
    q = 0.05
    exacta = PR.tasa_falsas(q, 3, 5)
    assert exacta == pytest.approx(PR.tasa_falsas_aprox(q, 3, 5),
                                   rel=0.25)
    rng = np.random.default_rng(3)
    bits = rng.random(400_000) < q
    ventana, eventos = 0, 0
    for b in bits:                    # la regla de decision.h, sin fin
        ventana = ((ventana << 1) | int(b)) & 31
        if bin(ventana).count("1") >= 3:
            eventos, ventana = eventos + 1, 0
    assert eventos / len(bits) == pytest.approx(exacta, rel=0.1)


def test_almacenamiento_y_trafico():
    assert PR.almacenamiento_mb(1024, 1, 1, 1) == pytest.approx(1)
    t = PR.trafico_mb_dia(0, 0, 0, estados_dia=1024, b_estado=984,
                          cabecera_b=40)
    assert t == pytest.approx(1.0)               # 1024 × 1024 B
    # un evento con 3 fotos de 12 KB añade 36 KB más 5 cabeceras y
    # dos JSON de 80 B
    extra = PR.trafico_mb_dia(1, 3, 12, estados_dia=0) * 1024 ** 2
    assert extra == pytest.approx(3 * 12 * 1024 + 5 * 40 + 160)


# --------------------------------------------- 7. simulada, broker y modelo
@pytest.mark.skipif(not disponible(), reason="sin Mosquitto")
def test_camara_simulada_hasta_el_modelo(tmp_path):
    import paho.mqtt.client as mqtt
    from vigilancia.modelo import ModeloVigilancia
    from vigilancia.simulada import CamaraSimulada, escena
    with BrokerLocal() as b:
        reloj = lambda: 1796292000.0      # noqa: E731 (3-12-2026)
        m = ModeloVigilancia(tmp_path / "fotos", reloj=reloj)
        recibidos = []
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "app")
        c.on_message = lambda c, u, msg: recibidos.append(
            (msg.topic, msg.payload, msg.retain))
        c.connect("127.0.0.1", b.puerto)
        c.subscribe([(P.SUSCRIPCION, 1), ("homeassistant/#", 1)])
        c.loop_start()
        time.sleep(0.3)
        cam = CamaraSimulada(puerto=b.puerto, reloj=reloj)
        cam.correr(escena())
        c.publish(*m.orden(cam.id, False), qos=1).wait_for_publish()
        time.sleep(0.5)
        cam.apagar()
        fin = time.time() + 3
        while time.time() < fin and not any(
                t.endswith("/disponible") and p == b"offline"
                for t, p, _ in recibidos):
            time.sleep(0.05)
        c.loop_stop()
        for tema, carga, _ in recibidos:
            m.procesar(tema, carga)
    cam_m = m.camaras["5im75a"]
    tipos = [e.tipo for e in cam_m.eventos]
    assert tipos == ["fin", "inicio"]
    assert cam_m.eventos[0].dur_s >= 5
    assert cam_m.fotos == 3                 # 6 s de persona: 0, 2 y 4 s
    assert cam_m.estado["armada"] is False  # obedeció a la orden
    assert cam_m.disponible == "offline"    # último deseo
    fotos = sorted((tmp_path / "fotos" / "5im75a").rglob("*.jpg"))
    assert len(fotos) == 3 and fotos[0].read_bytes()[:2] == b"\xff\xd8"
    # ninguna foto se retiene en el broker; el descubrimiento sí
    assert not any(t.endswith("/foto") and r for t, _, r in recibidos)
    # la purga: una carpeta de hace 8 días se borra, la de hoy no
    vieja = tmp_path / "fotos" / "5im75a" / "20261125"
    vieja.mkdir()
    (vieja / "x.jpg").write_bytes(b"x")
    assert m.purgar() == [vieja]
    assert len(list((tmp_path / "fotos").rglob("*.jpg"))) == 3


def test_ventana_tk_si_hay_pantalla(tmp_path):
    tk = pytest.importorskip("tkinter")
    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("sin pantalla para Tk")
    raiz.withdraw()
    sys.path.insert(0, str(REPO / "apps" / "vigilancia"))
    from vigilancia.modelo import ModeloVigilancia
    from vigilancia.simulada import foto_sintetica
    from vigilancia_tk import VentanaVigilancia
    m = ModeloVigilancia(tmp_path)
    v = VentanaVigilancia(raiz, m, None)
    v.cola.put(("libro/c1/vigilancia/estado",
                P.estado_json(True, False, True, 4).encode()))
    v.cola.put(("libro/c1/vigilancia/foto", foto_sintetica(1)))
    v.drenar()
    assert "persona" in v.estado.cget("text")
    assert v.foto_tk is not None and v.lista.get(0) == "c1"
    raiz.destroy()
