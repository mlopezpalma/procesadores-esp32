"""Pruebas del robot autónomo de dos núcleos (capítulo 75).

1. La simulación completa: da vueltas a la pista, se para ante un
   obstáculo sin tocarlo y sigue cuando se quita, se para ante una
   persona, pasa a FALLO por vuelco y por batería, busca la línea perdida.
2. El modo manual: obedece, se para si el mando calla y el láser frena.
3. comportamiento.h (proyecto 75a), compilado con g++, da lo mismo que
   comportamiento.py con 3000 entradas al azar.
4. El presupuesto de CPU: utilización, cota de Liu y Layland y tiempos
   de respuesta, contra un ejemplo resuelto a mano.
5. El protocolo BLE: los UUID del firmware, de la web y de Python casan,
   y los bytes son los mismos.
6. La telemetría del robot simulado atraviesa un Mosquitto local.
"""
from __future__ import annotations

import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from robot import autonomo as A  # noqa: E402
from robot import comportamiento as C  # noqa: E402
from robot import presupuesto as P  # noqa: E402
from robot import protocolo_ble as B  # noqa: E402
from robot import telemetria_robot as T  # noqa: E402

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[1]
FIRMWARE = REPO / "proyectos" / "75a-robot-autonomo" / "src"


def _primero(datos, estado, desde=0.0):
    k = np.where((datos["estado"] == estado) & (datos["t"] >= desde))[0]
    return datos["t"][k[0]] if len(k) else None


def test_vuelta_a_la_pista_sin_salirse():
    esc = A.Escenario()
    d = A.simular(esc, 30.0)
    lateral = A.error_lateral(esc, d)
    recorrido = np.sum(np.abs(d["v"])) * 0.005
    assert recorrido > esc.pista.longitud()           # más de una vuelta
    assert lateral[200:].max() < 0.02                  # menos de 2 cm
    assert A.tiempos_en_estado(d)["busca_linea"] == 0.0


def test_obstaculo_para_sin_tocar_y_sigue_al_quitarlo():
    esc = A.Escenario(obstaculos=[A.Obstaculo(1.2, 0.0, 0.05, hasta=10.0)])
    d = A.simular(esc, 16.0)
    assert d["choques"] == []
    t_obst = _primero(d, C.OBSTACULO)
    assert t_obst is not None and t_obst < 10.0
    parado = (d["t"] > t_obst + 0.5) & (d["t"] < 10.0)
    assert np.all(np.abs(d["v"][parado]) < 1e-3)
    holgura = np.hypot(d["x"] - 1.2, d["y"]) - 0.05 - esc.radio_robot
    assert holgura[d["t"] < 10].min() > 0.10           # se queda a más de 10 cm
    t_sigue = _primero(d, C.SIGUE_LINEA, desde=10.0)
    assert 10.9 < t_sigue < 11.5                       # 1 s libre y sigue


def test_persona_en_el_pasillo_para_al_robot():
    esc = A.Escenario(personas=[A.Persona(1.5, -1.0, 0.0, 0.5)])
    d = A.simular(esc, 14.0)
    k = np.where(d["estado"] == C.PERSONA)[0]
    assert len(k) > 0
    assert np.all(np.abs(d["v"][k[60:]]) < 0.01)       # parado (tras frenar)
    assert d["estado"][-1] == C.SIGUE_LINEA           # y sigue después
    # 2 s mínimo: la persona cruza el pasillo de 0,5 m a 0,5 m/s
    assert d["t"][k[-1]] - d["t"][k[0]] >= 2.0


@pytest.mark.parametrize("cambio,motivo", [
    ({"inclinacion": {5.0: 40.0}}, C.VUELCO),
    ({"bateria": 11.0, "descarga": 0.1}, C.BATERIA),
])
def test_fallos_paran_y_solo_salen_al_rearmar(cambio, motivo):
    esc = A.Escenario(**cambio)
    d = A.simular(esc, 12.0)
    t_fallo = _primero(d, C.FALLO)
    assert t_fallo is not None
    despues = d["t"] > t_fallo + 0.3
    assert np.all(d["estado"][despues] == C.FALLO)
    assert np.all(np.abs(d["v"][despues]) < 1e-3)
    comp = C.Comportamiento()
    comp.paso(C.Entradas(t=0, orden=C.ORDEN_AUTO, t_obst=0, t_linea=0, linea_vista=True))
    s = comp.paso(C.Entradas(t=20, inclinacion=45.0))
    assert (s.estado, s.motivo) == (C.FALLO, C.VUELCO)
    assert comp.paso(C.Entradas(t=40)).estado == C.FALLO            # sigue en fallo
    assert comp.paso(C.Entradas(t=60, orden=C.REARMAR)).estado == C.ESPERA


def test_sensor_mudo_es_fallo_en_automatico():
    comp = C.Comportamiento()
    comp.paso(C.Entradas(t=0, orden=C.ORDEN_AUTO, t_obst=0, t_linea=0, linea_vista=True))
    s = comp.paso(C.Entradas(t=400, t_obst=0, t_linea=400, linea_vista=True))
    assert (s.estado, s.motivo) == (C.FALLO, C.TOF_MUDO)


def test_radar_mudo_es_fallo_en_automatico():
    comp = C.Comportamiento()
    comp.paso(C.Entradas(t=0, orden=C.ORDEN_AUTO, t_obst=0, t_linea=0, linea_vista=True))
    s = comp.paso(C.Entradas(t=400, t_obst=400, t_linea=400, t_persona=0, linea_vista=True))
    assert (s.estado, s.motivo) == (C.FALLO, C.RADAR_MUDO)


def test_linea_perdida_busca_hacia_donde_se_vio_y_la_encuentra():
    esc = A.Escenario(pose0=(0.0, -0.06, 0.0))          # 6 cm a la derecha
    d = A.simular(esc, 6.0)
    assert d["w"][(d["t"] > 0.2) & (d["t"] < 0.4)].mean() > 0    # gira a la izquierda
    assert _primero(d, C.SIGUE_LINEA) is not None
    lejos = A.Escenario(pose0=(0.0, -0.8, -math.pi / 2))         # sin línea a la vista
    d2 = A.simular(lejos, 6.0)
    assert d2["estado"][-1] == C.ESPERA                           # se rinde a los 4 s


def test_manual_obedece_calla_y_el_laser_frena():
    mando = {round(0.1 * k, 2): (0.2, 0.0) for k in range(1, 30)}   # 3 s de mando
    esc = A.Escenario(ordenes={0.05: C.ORDEN_MANUAL}, mando=mando,
                      obstaculos=[A.Obstaculo(5.0, 0.0)])
    d = A.simular(esc, 4.0)
    assert d["v"][(d["t"] > 1.0) & (d["t"] < 2.9)].min() > 0.15
    assert np.all(np.abs(d["v"][d["t"] > 3.8]) < 0.01)             # 0,5 s sin mando
    pared = A.Escenario(ordenes={0.05: C.ORDEN_MANUAL},
                        mando={round(0.1 * k, 2): (0.3, 0.0) for k in range(1, 80)},
                        obstaculos=[A.Obstaculo(1.0, 0.0, 0.05)])
    d2 = A.simular(pared, 8.0)
    assert d2["choques"] == []


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("arnes74") / "arnes_comportamiento"
    subprocess.run([gpp, "-O2", "-std=c++17", "-I", str(FIRMWARE),
                    str(AQUI / "arnes_comportamiento.cpp"), "-o", str(exe)], check=True)
    return exe


def test_cpp_igual_que_python(arnes):
    rng = np.random.default_rng(74)
    comp = C.Comportamiento()
    lineas, esperado = [], []
    t = t_linea = t_obst = t_mando = t_persona = 0
    for _ in range(3000):
        t += 20
        if rng.random() < 0.6:
            t_linea = t - int(rng.integers(0, 60))
        if rng.random() < 0.7:
            t_obst = t - int(rng.integers(0, 40))
        if rng.random() < 0.2:
            t_mando = t
        if rng.random() < 0.6:
            t_persona = t - int(rng.integers(0, 60))
        e = C.Entradas(
            t=t, orden=int(rng.choice(5, p=[0.9, 0.02, 0.03, 0.04, 0.01])),
            v_mando=round(float(rng.uniform(-0.3, 0.3)), 2), w_mando=round(float(rng.uniform(-2, 2)), 2),
            t_mando=t_mando, linea_vista=bool(rng.random() < 0.9),
            e_linea=round(float(rng.uniform(-1, 1)), 3), t_linea=t_linea,
            d_obst=round(float(rng.choice([rng.uniform(0.05, 1.5), math.inf])), 3), t_obst=t_obst,
            d_persona=round(float(rng.choice([rng.uniform(0.3, 3), math.inf], p=[0.1, 0.9])), 3),
            t_persona=t_persona,
            inclinacion=float(rng.choice([2.0, 45.0], p=[0.995, 0.005])), v_bateria=11.5)
        s = comp.paso(e)
        esperado.append((s.estado, s.v, s.w, s.motivo))
        inf = lambda x: -1 if math.isinf(x) else x  # noqa: E731
        lineas.append(f"{e.t} {e.orden} {e.v_mando} {e.w_mando} {e.t_mando} {int(e.linea_vista)} "
                      f"{e.e_linea} {e.t_linea} {inf(e.d_obst)} {e.t_obst} {inf(e.d_persona)} "
                      f"{e.t_persona} {e.inclinacion} {e.v_bateria}")
    r = subprocess.run([str(arnes)], input="\n".join(lineas) + "\n", capture_output=True,
                       text=True, check=True)
    cpp = [ln.split() for ln in r.stdout.splitlines()]
    assert len(cpp) == len(esperado)
    estados = set()
    for (est, v, w, mot), c in zip(esperado, cpp):
        assert (est, mot) == (int(c[0]), int(c[3]))
        assert v == pytest.approx(float(c[1]), abs=1e-4)
        assert w == pytest.approx(float(c[2]), abs=1e-3)
        estados.add(est)
    assert len(estados) >= 6                           # se han recorrido casi todos


def test_tiempo_de_respuesta_ejemplo_a_mano():
    # Tres tareas (T, C) = (5, 1), (10, 2), (20, 5): U = 0,2 + 0,2 + 0,25 = 0,65.
    # R₁ = 1; R₂ = 2 + ⌈R/5⌉·1 → 3; R₃ = 5 + ⌈R/5⌉ + 2⌈R/10⌉: 5 → 8 → 9 → 9.
    tareas = [P.Tarea("a", 0, 5, 1, 3), P.Tarea("b", 0, 10, 2, 2), P.Tarea("c", 0, 20, 5, 1)]
    assert P.utilizacion(tareas, 0) == pytest.approx(0.65)
    assert P.tiempo_respuesta(tareas, 0) == {"a": 1, "b": 3, "c": 9}
    assert P.cota_liu_layland(1) == 1.0
    assert P.cota_liu_layland(3) == pytest.approx(0.7798, abs=1e-4)
    assert P.cota_liu_layland(1000) == pytest.approx(math.log(2), abs=1e-3)
    demasiado = tareas + [P.Tarea("d", 0, 20, 8, 0)]
    assert math.isinf(P.tiempo_respuesta(demasiado, 0)["d"])


def test_presupuesto_del_75a_cabe_en_los_dos_nucleos():
    for nucleo in (0, 1):
        r = P.tiempo_respuesta(P.TAREAS_75A, nucleo)
        assert all(math.isfinite(v) for v in r.values())
        n = sum(t.nucleo == nucleo for t in P.TAREAS_75A)
        assert P.utilizacion(P.TAREAS_75A, nucleo) < P.cota_liu_layland(n)


def test_uuid_y_bytes_iguales_en_firmware_web_y_python():
    cpp = (FIRMWARE / "mando_ble.cpp").read_text(encoding="utf-8")
    js = (REPO / "web" / "robot" / "protocolo.js").read_text(encoding="utf-8")
    for uuid in (B.SERVICIO, B.ORDEN, B.ESTADO):
        assert f'"{uuid}"' in cpp
    raiz = re.search(r'RAIZ = "([^"]+)"', js).group(1)
    assert {c + raiz for c in re.findall(r'"(7a74000\d)" \+ RAIZ', js)} == {B.SERVICIO, B.ORDEN, B.ESTADO}
    assert B.codificar_orden("mando", 0.25, -1.5) == bytes([0, 25, 256 - 30])
    assert B.decodificar_orden(B.codificar_orden("mando", 0.25, -1.5)) == pytest.approx((0, 0.25, -1.5))
    e = B.codificar_estado(C.SIGUE_LINEA, 0, 0.25, 0.3, 11.1)
    assert e == bytes([2, 0, 0xFA, 0x00, 0x2C, 0x01, 0x5C, 0x2B])   # los de robot.test.js
    assert B.decodificar_estado(e)["d_obst"] == 0.3


def test_telemetria_por_mosquitto():
    from mqtt.broker_local import BrokerLocal, disponible
    if not disponible():
        pytest.skip("sin Mosquitto")
    import paho.mqtt.client as mqtt
    esc = A.Escenario(obstaculos=[A.Obstaculo(1.2, 0.0, 0.05, hasta=8.0)])
    d = A.simular(esc, 12.0)
    recibidos, resumen = [], T.Resumen()
    with BrokerLocal() as b:
        sub = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "panel")
        sub.on_message = lambda c, u, m: recibidos.append(m)
        sub.connect("127.0.0.1", b.puerto)
        sub.subscribe("robot/+/#", qos=1)
        sub.loop_start()
        robot = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "robot-sim")
        robot.will_set("robot/sim001/disponible", "offline", qos=1, retain=True)
        robot.connect("127.0.0.1", b.puerto)
        robot.loop_start()
        robot.publish("robot/sim001/disponible", "online", qos=1, retain=True).wait_for_publish()
        for j in range(0, len(d["t"]), 100):           # cada 500 ms, como el firmware
            robot.publish("robot/sim001/telemetria", T.json_de_simulacion(d, j), qos=1).wait_for_publish()
        limite = time.time() + 5
        while len(recibidos) < 1 + len(range(0, len(d["t"]), 100)) and time.time() < limite:
            time.sleep(0.05)
        robot.loop_stop()
        sub.loop_stop()
    for m in recibidos:
        if m.topic.endswith("/telemetria"):
            resumen.meter(T.leer(m.payload))
    assert resumen.mensajes == len(range(0, len(d["t"]), 100))
    assert {"sigue_linea", "obstaculo"} <= set(resumen.estados)
    assert any(a == "obstaculo" for _, _, a in resumen.transiciones)
    with pytest.raises(ValueError):
        T.leer('{"t": 1}')
