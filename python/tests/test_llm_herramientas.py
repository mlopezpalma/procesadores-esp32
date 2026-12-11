"""Pruebas del uso de herramientas del capítulo 71.

1. validar(): lista blanca, tipos, rangos, placas y argumentos de más.
2. El bucle de Ordenes contra la API simulada: una orden buena se
   publica; una propuesta mala (brillo 500, herramienta inventada)
   no se publica y vuelve al modelo como tool_result con is_error.
3. De punta a punta con un Mosquitto privado y un ESP32 simulado que
   vuelve a validar la orden y publica su estado retenido.
Sin clave real: todo va contra llm.api_simulada en 127.0.0.1.
"""
from __future__ import annotations

import json
import sys
import threading
import time
from pathlib import Path

import pytest

anthropic = pytest.importorskip("anthropic")

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from llm import herramientas as H  # noqa: E402
from llm.api_simulada import ApiSimulada  # noqa: E402
from mqtt import broker_local  # noqa: E402

PLACAS = ["salon", "taller"]


@pytest.fixture(autouse=True)
def sin_credenciales(monkeypatch):
    for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
              "ANTHROPIC_BASE_URL", "ANTHROPIC_PROFILE"):
        monkeypatch.delenv(v, raising=False)


# ---------------------------------------------------------------- 1
@pytest.mark.parametrize("nombre,entrada,motivo", [
    ("abrir_puerta", {"placa": "salon"}, "no permitida"),
    ("poner_luz", {"placa": "garaje", "brillo": 10}, "desconocida"),
    ("poner_luz", {"placa": "salon", "brillo": 101}, "fuera de"),
    ("poner_luz", {"placa": "salon", "brillo": -1}, "fuera de"),
    ("poner_luz", {"placa": "salon", "brillo": "50"}, "entero"),
    ("poner_luz", {"placa": "salon", "brillo": True}, "entero"),
    ("poner_rele", {"placa": "salon", "encendido": 1}, "true o false"),
    ("poner_rele", {"placa": "salon", "encendido": True, "x": 1},
     "de más"),
    ("leer_estado", "salon", "objeto"),
])
def test_validar_rechaza(nombre, entrada, motivo):
    with pytest.raises(H.OrdenRechazada, match=motivo):
        H.validar(nombre, entrada, set(PLACAS))


def test_validar_acepta_y_traduce():
    assert H.validar("poner_luz", {"placa": "salon", "brillo": 0},
                     set(PLACAS)) == {"placa": "salon", "orden": "luz",
                                      "valor": 0}
    assert H.validar("poner_rele", {"placa": "taller",
                                    "encendido": True},
                     set(PLACAS))["valor"] == 1


def test_definiciones_son_estrictas():
    for d in H.definiciones(PLACAS):
        assert d["strict"] is True
        assert d["input_schema"]["additionalProperties"] is False
        assert d["name"] in H.LISTA_BLANCA


# ---------------------------------------------------------------- 2
@pytest.fixture
def api():
    with ApiSimulada(clave="sk-prueba") as a:
        yield a


def ordenes(api, publicadas, estado=None):
    c = anthropic.Anthropic(api_key="sk-prueba", base_url=api.url,
                            max_retries=0)
    return H.Ordenes(c, "claude-sonnet-5-5", PLACAS,
                     lambda t, m: publicadas.append((t, json.loads(m))),
                     estado or (lambda p: None))


def test_orden_valida_se_publica(api):
    api.reglas.append((r"luz", "poner_luz",
                       {"placa": "salon", "brillo": 40}))
    pub = []
    r = ordenes(api, pub).pedir("Pon la luz del salón al 40 %")
    assert pub == [("libro/salon/llm/orden",
                    {"orden": "luz", "valor": 40, "id": 1})]
    assert r.texto.startswith("Hecho: enviado: luz=40")
    assert r.acciones and not r.rechazos and r.entrada > 0
    # la petición llevó las herramientas y tool_choice no se fuerza
    pet = api.peticiones[0]
    assert {t["name"] for t in pet["tools"]} == set(H.LISTA_BLANCA)
    assert "tool_choice" not in pet


def test_propuesta_mala_no_se_publica(api):
    api.reglas.append((r"luz", "poner_luz",
                       {"placa": "salon", "brillo": 500}))
    pub = []
    r = ordenes(api, pub).pedir("Pon la luz al máximo absoluto")
    assert pub == [] and "fuera de" in r.rechazos[0]
    devuelto = api.peticiones[-1]["messages"][-1]["content"][0]
    assert devuelto["type"] == "tool_result" and devuelto["is_error"]
    assert r.texto.startswith("No he podido")


def test_herramienta_inventada_por_guion(api):
    api.guion.append({"content": [{"type": "tool_use", "id": "toolu_x",
                                   "name": "abrir_puerta",
                                   "input": {"placa": "salon"}}]})
    pub = []
    r = ordenes(api, pub).pedir("Abre la puerta")
    assert pub == [] and "no permitida" in r.rechazos[0]


def test_leer_estado_no_publica(api):
    api.reglas.append((r"temperatura", "leer_estado",
                       {"placa": "taller"}))
    pub = []
    r = ordenes(api, pub, lambda p: {"luz": 0, "rele": 1,
                                     "temp": 41.5}).pedir(
        "¿Qué temperatura hay en el taller?")
    assert pub == [] and "41.5" in r.texto


def test_limite_de_rondas(api):
    for _ in range(H.MAX_RONDAS):
        api.guion.append({"content": [{"type": "tool_use",
                                       "id": f"toolu_{_}",
                                       "name": "leer_estado",
                                       "input": {"placa": "salon"}}]})
    r = ordenes(api, []).pedir("Mira el estado sin parar")
    assert "número de pasos" in r.texto
    assert len(api.peticiones) == H.MAX_RONDAS


# ---------------------------------------------------------------- 3
class Esp32Simulado:
    """Hace lo mismo que el proyecto 71f: valida otra vez, aplica y
    publica el estado retenido. Valida con las mismas reglas que
    ordenes_libro.h (lista blanca, rangos e id repetido)."""
    RANGOS = {"luz": (0, 100), "rele": (0, 1), "estado": (0, 0)}

    def __init__(self, puerto, placa):
        import paho.mqtt.client as mqtt
        self.placa, self.luz, self.rele = placa, 0, 0
        self.rechazos, self.ultimo_id = [], None
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.c.on_message = self._orden
        listo = threading.Event()
        self.c.on_subscribe = lambda *a: listo.set()
        self.c.connect("127.0.0.1", puerto)
        self.c.loop_start()
        self.c.subscribe(H.tema_orden(placa), 1)
        assert listo.wait(3)
        self._publicar()

    def _publicar(self):
        e = {"luz": self.luz, "rele": self.rele, "temp": 40.0}
        self.c.publish(H.tema_estado(self.placa), json.dumps(e), 1,
                       retain=True)

    def _orden(self, cli, datos, m):
        try:
            d = json.loads(m.payload)
            lo, hi = self.RANGOS[d["orden"]]
            if not lo <= d["valor"] <= hi or d["id"] == self.ultimo_id:
                raise ValueError
        except (ValueError, KeyError, TypeError):
            self.rechazos.append(m.payload)
            return
        self.ultimo_id = d["id"]
        if d["orden"] == "luz":
            self.luz = d["valor"]
        elif d["orden"] == "rele":
            self.rele = d["valor"]
        self._publicar()


@pytest.mark.skipif(not broker_local.disponible(),
                    reason="Mosquitto no está instalado")
def test_de_punta_a_punta_con_mosquitto(api):
    api.reglas.append((r"rel[eé]", "poner_rele",
                       {"placa": "taller", "encendido": True}))
    with broker_local.BrokerLocal() as b:
        placa = Esp32Simulado(b.puerto, "taller")
        puente = H.PuenteMqtt("127.0.0.1", b.puerto, PLACAS)
        c = anthropic.Anthropic(api_key="sk-prueba", base_url=api.url,
                                max_retries=0)
        o = H.Ordenes(c, "claude-sonnet-5-5", PLACAS, puente.publicar,
                      puente.estado)
        r = o.pedir("Enciende el relé del taller")
        fin = time.monotonic() + 3
        while placa.rele != 1 and time.monotonic() < fin:
            time.sleep(0.02)
        assert placa.rele == 1 and r.acciones
        # alguien publica a mano algo fuera de rango: la placa no obedece
        puente.publicar(H.tema_orden("taller"),
                        json.dumps({"orden": "luz", "valor": 900,
                                    "id": 77}))
        fin = time.monotonic() + 3
        while not placa.rechazos and time.monotonic() < fin:
            time.sleep(0.02)
        assert placa.rechazos and placa.luz == 0
        while puente.estado("taller", ) is None and time.monotonic() < fin:
            time.sleep(0.02)
        assert puente.estado("taller")["rele"] == 1
        puente.cerrar()
        placa.c.loop_stop()
        placa.c.disconnect()
