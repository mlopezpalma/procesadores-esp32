"""Pruebas de MQTT contra un Mosquitto real (capítulos 42 y 43).

Cada prueba arranca su propio Mosquitto en un puerto libre
(/usr/sbin/mosquitto) y lo para al terminar. Si no está instalado,
las pruebas se saltan. El espía decodifica el tráfico real para
comprobar los flujos de QoS 0, 1 y 2 que dibuja el capítulo.
"""
from __future__ import annotations

import json
import re
import shutil
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

import paho.mqtt.client as mqtt
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from mqtt import broker_local, ha  # noqa: E402
from mqtt.banco import medir  # noqa: E402
from mqtt.broker_local import BrokerLocal  # noqa: E402
from mqtt.dispositivo import Dispositivo  # noqa: E402
from mqtt.espia import Espia  # noqa: E402
from mqtt.orden import pedir  # noqa: E402

INFRA = AQUI.parent.parent / "infra"
pytestmark = pytest.mark.skipif(not broker_local.disponible(),
                                reason="Mosquitto no está instalado")


class Oyente:
    """Suscriptor que guarda (tema, carga, retain) de lo que llega."""

    def __init__(self, puerto, filtro, usuario=None, clave=None,
                 **kw):
        self.msgs = []
        self.hay = threading.Condition()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, **kw)
        if usuario:
            self.c.username_pw_set(usuario, clave)
        listo = threading.Event()
        self.c.on_subscribe = lambda *a: listo.set()
        self.c.on_message = self._msg
        self.c.connect("127.0.0.1", puerto)
        self.c.loop_start()
        self.c.subscribe(filtro, 1)
        assert listo.wait(3)

    def _msg(self, cli, datos, m):
        with self.hay:
            self.msgs.append((m.topic, m.payload.decode(), m.retain))
            self.hay.notify_all()

    def esperar(self, n=1, segundos=3.0):
        with self.hay:
            self.hay.wait_for(lambda: len(self.msgs) >= n, segundos)
        return self.msgs

    def cerrar(self):
        self.c.disconnect()
        self.c.loop_stop()


def esperar_espia(e, condicion, segundos=10.0):
    """Espera a que el espía haya visto lo que pide `condicion(tipos)`; con la máquina cargada, una pausa fija no basta."""
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        if condicion(e.tipos()):
            return True
        time.sleep(0.02)
    return False


def cliente(puerto, cid, proto=mqtt.MQTTv311, **kw):
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=cid,
                    protocol=proto, **kw)
    c.connect("127.0.0.1", puerto, keepalive=kw.get("ka", 60))
    c.loop_start()
    return c


@pytest.mark.parametrize("qos,esperado", [
    (0, ["C→B PUBLISH"]),
    (1, ["C→B PUBLISH", "B→C PUBACK"]),
    (2, ["C→B PUBLISH", "B→C PUBREC", "C→B PUBREL",
         "B→C PUBCOMP"]),
])
def test_flujos_qos_vistos_por_el_espia(qos, esperado):
    with BrokerLocal() as b:
        e = Espia(("127.0.0.1", b.puerto))
        c = cliente(e.puerto, f"q{qos}")
        assert esperar_espia(
            e, lambda t: any("CONNACK" in x for x in t))
        c.publish("libro/prueba", b"22.5", qos=qos).wait_for_publish(10)
        assert esperar_espia(e, lambda t: esperado[-1] in t)
        c.disconnect()
        c.loop_stop()
        esperar_espia(e, lambda t: any("DISCONNECT" in x for x in t), 3)
        e.cerrar()
        tipos = [t for t in e.tipos() if "CONNECT" not in t
                 and "CONNACK" not in t and "DISCONNECT" not in t]
        assert tipos == esperado
        pub = [p for _, _, p in e.registro if p["tipo"] == "PUBLISH"]
        assert pub[0]["qos"] == qos and pub[0]["carga"] == b"22.5"


def test_keep_alive_envia_pingreq():
    with BrokerLocal() as b:
        e = Espia(("127.0.0.1", b.puerto))
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                        client_id="ka")
        c.connect("127.0.0.1", e.puerto, keepalive=1)
        c.loop_start()
        time.sleep(2.6)
        c.disconnect()
        c.loop_stop()
        e.cerrar()
        tipos = e.tipos()
        assert "C→B PINGREQ" in tipos and "B→C PINGRESP" in tipos
        connect = e.registro[0][2]
        assert connect["tipo"] == "CONNECT"
        assert connect["keep_alive"] == 1


def test_connack_mqtt5_de_mosquitto_trae_propiedades():
    with BrokerLocal() as b:
        e = Espia(("127.0.0.1", b.puerto))
        c = cliente(e.puerto, "v5", mqtt.MQTTv5)
        assert esperar_espia(
            e, lambda t: any("CONNACK" in x for x in t))
        c.disconnect()
        c.loop_stop()
        e.cerrar()
        connack = [p for _, _, p in e.registro
                   if p["tipo"] == "CONNACK"][0]
        assert connack["version"] == 5 and connack["codigo"] == 0
        assert isinstance(connack["propiedades"], dict)


def test_retain_y_last_will_del_dispositivo():
    with BrokerLocal() as b:
        d = Dispositivo("sim1", "127.0.0.1", b.puerto)
        d.arrancar()
        assert d.conectado.wait(3)
        time.sleep(0.2)
        # Un suscriptor que llega tarde recibe el estado retenido.
        o = Oyente(b.puerto, "libro/sim1/estado")
        assert o.esperar(1)[0] == ("libro/sim1/estado", "online", True)
        d.parar(limpio=False)               # corte sin DISCONNECT
        msgs = o.esperar(2, 5)
        assert msgs[1][:2] == ("libro/sim1/estado", "offline")
        o.cerrar()


def test_rele_obedece_y_responde_por_mqtt5():
    with BrokerLocal() as b:
        d = Dispositivo("sim2", "127.0.0.1", b.puerto)
        d.arrancar()
        assert d.conectado.wait(3)
        assert pedir("libro/sim2/rele/set", "on", "127.0.0.1",
                     b.puerto) == "ON"
        o = Oyente(b.puerto, "libro/sim2/rele")
        assert o.esperar(1)[0] == ("libro/sim2/rele", "ON", True)
        assert pedir("libro/nadie/rele/set", "ON", "127.0.0.1",
                     b.puerto, espera=0.5) is None
        o.cerrar()
        d.parar()


def test_acl_del_repositorio_limita_cada_placa():
    acl = (INFRA / "mosquitto" / "acl").read_text(encoding="utf-8")
    usuarios = {"panel": "p", "sensor1": "s1", "sensor2": "s2"}
    with BrokerLocal(usuarios=usuarios, acl=acl) as b:
        o = Oyente(b.puerto, "libro/#", "panel", "p")
        for u in ("sensor1", "sensor2"):
            c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                            client_id=u)
            c.username_pw_set(u, usuarios[u])
            c.connect("127.0.0.1", b.puerto)
            c.loop_start()
            # Cada uno intenta escribir en su rama y en la del otro.
            for destino in ("sensor1", "sensor2"):
                c.publish(f"libro/{destino}/temperatura", u,
                          qos=1).wait_for_publish(2)
            c.disconnect()
            c.loop_stop()
        time.sleep(0.5)
        temas = sorted((t, p) for t, p, _ in o.msgs)
        assert temas == [("libro/sensor1/temperatura", "sensor1"),
                         ("libro/sensor2/temperatura", "sensor2")]
        o.cerrar()


def test_clave_mala_es_rechazada():
    with BrokerLocal(usuarios={"panel": "buena"}) as b:
        codigos = []
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.on_connect = lambda cl, u, f, rc, p: codigos.append(rc)
        c.username_pw_set("panel", "mala")
        c.connect("127.0.0.1", b.puerto)
        c.loop_start()
        time.sleep(0.5)
        c.loop_stop()
        assert codigos and codigos[0].is_failure


def test_websocket():
    with BrokerLocal(websockets=True) as b:
        o = Oyente(b.puerto, "libro/ws")
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                        transport="websockets")
        c.connect("127.0.0.1", b.puerto_ws)
        c.loop_start()
        c.publish("libro/ws", "hola", qos=1).wait_for_publish(3)
        assert o.esperar(1)[0][:2] == ("libro/ws", "hola")
        c.disconnect()
        c.loop_stop()
        o.cerrar()


@pytest.fixture(scope="module")
def certs(tmp_path_factory):
    if not shutil.which("openssl"):
        pytest.skip("sin openssl")
    d = tmp_path_factory.mktemp("certs")
    r = subprocess.run(["bash", str(INFRA / "certificados.sh"), str(d),
                        "127.0.0.1", "sensor1"], capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stderr
    return d


def test_certificados_y_cabecera_para_el_esp32(certs):
    h = (certs / "tls_sensor1.h").read_text()
    for nombre in ("CA_PEM", "CERT_PEM", "CLAVE_PEM"):
        assert f"static const char {nombre}[]" in h
    assert "BEGIN EC PRIVATE KEY" in h


def test_tls_mutuo(certs):
    tls = {"ca": certs / "ca.crt", "cert": certs / "servidor.crt",
           "key": certs / "servidor.key", "pedir_cert": True}
    with BrokerLocal(tls=tls) as b:
        resultados = {}
        for nombre, con_cert in (("con", True), ("sin", False)):
            ok = threading.Event()
            c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
            c.on_connect = lambda cl, u, f, rc, p, ok=ok: \
                rc.is_failure or ok.set()
            kw = {"ca_certs": str(certs / "ca.crt")}
            if con_cert:
                kw.update(certfile=str(certs / "sensor1.crt"),
                          keyfile=str(certs / "sensor1.key"))
            c.tls_set(cert_reqs=ssl.CERT_REQUIRED, **kw)
            try:
                c.connect("127.0.0.1", b.puerto_tls)
                c.loop_start()
                resultados[nombre] = ok.wait(2)
                c.loop_stop()
            except (ssl.SSLError, OSError):
                resultados[nombre] = False
        assert resultados == {"con": True, "sin": False}


def test_puente_entre_dos_brokers():
    with BrokerLocal() as nube:
        extra = (f"connection nube\naddress 127.0.0.1:{nube.puerto}\n"
                 "remote_clientid casa-puente\ncleansession false\n"
                 "topic libro/+/temperatura out 1\n"
                 "topic libro/+/+/set in 1\n")
        with BrokerLocal(extra=extra) as casa:
            o_nube = Oyente(nube.puerto, "libro/#")
            o_casa = Oyente(casa.puerto, "libro/+/rele/set")
            time.sleep(1.0)                     # que el puente entre
            c = cliente(casa.puerto, "s1")
            c.publish("libro/s1/temperatura", "21", 1) \
                .wait_for_publish()
            n = cliente(nube.puerto, "movil")
            n.publish("libro/s1/rele/set", "ON", 1).wait_for_publish()
            assert ("libro/s1/temperatura", "21") in \
                [m[:2] for m in o_nube.esperar(1)]
            assert o_casa.esperar(1)[0][:2] == ("libro/s1/rele/set",
                                                "ON")
            for x in (c, n):
                x.disconnect()
                x.loop_stop()
            o_nube.cerrar()
            o_casa.cerrar()


def test_configuracion_del_repositorio_arranca(certs, tmp_path):
    """mosquitto.conf de infra/ con puertos libres y rutas de prueba."""
    conf = (INFRA / "mosquitto" / "mosquitto.conf").read_text()
    puertos = iter(broker_local.puerto_libre() for _ in range(3))
    conf = re.sub(r"^listener \d+",
                  lambda m: f"listener {next(puertos)}", conf,
                  flags=re.M)
    conf = conf.replace("../certs/", f"{certs}/")
    conf = conf.replace("./datos/", f"{tmp_path}/")
    conf = conf.replace("./passwd", f"{tmp_path}/passwd")
    conf = conf.replace("./acl", str(INFRA / "mosquitto" / "acl"))
    (tmp_path / "passwd").touch()
    subprocess.run([broker_local.PASSWD, "-b", str(tmp_path / "passwd"),
                    "panel", "p"], check=True)
    (tmp_path / "m.conf").write_text(conf)
    p = subprocess.Popen([broker_local.MOSQUITTO, "-c",
                          str(tmp_path / "m.conf")],
                         stderr=subprocess.PIPE, text=True)
    try:
        primero = int(re.search(r"^listener (\d+)", conf,
                                re.M).group(1))
        broker_local.esperar_puerto(primero)
        assert p.poll() is None
    finally:
        p.terminate()
        p.wait(3)


def test_descubrimiento_home_assistant():
    c = ha.carga("a1b2c3")
    assert ha.comprobar(c) == []
    assert ha.tema_config("a1b2c3") == \
        "homeassistant/device/a1b2c3/config"
    malo = json.loads(json.dumps(c))
    del malo["components"]["rele"]["platform"]
    malo["components"]["luz"]["unique_id"] = c["components"]["temp"][
        "unique_id"]
    assert len(ha.comprobar(malo)) == 2
    with BrokerLocal() as b:
        p = cliente(b.puerto, "ha")
        p.publish(ha.tema_config("a1b2c3"), json.dumps(c), 1,
                  retain=True).wait_for_publish()
        o = Oyente(b.puerto, "homeassistant/#")
        tema, carga, retenido = o.esperar(1)[0]
        assert retenido and json.loads(carga)["components"]["temp"][
            "platform"] == "sensor"
        o.cerrar()
        p.disconnect()
        p.loop_stop()


def test_banco_rapido():
    r = medir(n_lat=50, m_caudal=300)
    for q in ("0", "1", "2"):
        d = r["qos"][q]
        assert d["lat_perdidos"] == 0
        assert d["caudal_recibidos"] == 300
        assert 0 < d["lat_min_us"] <= d["lat_mediana_us"] <= \
            d["lat_p99_us"]
