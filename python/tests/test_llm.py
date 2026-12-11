"""Pruebas del capítulo 71: pasarela LLM sin clave real y sin red.

Todo se prueba contra llm.api_simulada, un servidor local que imita
la API de Messages (respuesta JSON y flujo SSE). Ninguna prueba usa
una clave real ni sale de 127.0.0.1.

1. Precios y límites (cubo de fichas, presupuesto diario).
2. El SDK oficial habla con la API simulada: cabeceras, errores y
   flujo SSE.
3. La pasarela: tokens de dispositivo, 401, 413, 429 con
   Retry-After, preguntas, flujo, imagen y voz; la clave de la API no
   aparece nunca en lo que recibe el ESP32.
"""
from __future__ import annotations

import base64
import json
import sys
import threading
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
import pytest

anthropic = pytest.importorskip("anthropic")

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from llm import precios, voz  # noqa: E402
from llm.api_simulada import ApiSimulada  # noqa: E402
from llm.limites import (CuboFichas, LimiteSuperado,  # noqa: E402
                         Presupuesto)
from llm.pasarela import Config, Dispositivo, Pasarela, servir  # noqa

CLAVE = "sk-ant-prueba-que-no-debe-salir"


@pytest.fixture(autouse=True)
def sin_credenciales(monkeypatch):
    """El SDK lee credenciales del entorno y les da prioridad: se
    quitan para que solo use la clave falsa de la prueba."""
    for v in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
              "ANTHROPIC_BASE_URL", "ANTHROPIC_PROFILE",
              "ANTHROPIC_FEDERATION_RULE_ID", "ANTHROPIC_IDENTITY_TOKEN",
              "ANTHROPIC_IDENTITY_TOKEN_FILE"):
        monkeypatch.delenv(v, raising=False)


# ---------------------------------------------------------------- 1
def test_precios_y_tramo_de_haiku():
    assert precios.coste("claude-sonnet-5-5", 1_000_000, 0) == 2.0
    assert precios.coste("claude-sonnet-5-5", 0, 1_000_000) == 10.0
    assert precios.coste("claude-haiku-5-5", 100_000, 0) == \
        pytest.approx(0.01)
    # por encima de 100 000 tokens de entrada cambia la tarifa
    assert precios.coste("claude-haiku-5-5", 100_001, 0) == \
        pytest.approx(100_001 * 0.5 / 1e6)
    with pytest.raises(KeyError):
        precios.coste("modelo-inventado", 1, 1)


class Reloj:
    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t


def test_cubo_de_fichas_deja_rafaga_y_frena():
    r = Reloj()
    c = CuboFichas(capacidad=3, por_minuto=6, reloj=r)
    for _ in range(3):
        c.tomar()
    with pytest.raises(LimiteSuperado) as e:
        c.tomar()
    assert e.value.espera_s == pytest.approx(10.0)  # 60 s / 6
    r.t = 10.0
    c.tomar()                                         # ya hay una


def test_presupuesto_diario_se_reinicia_al_cambiar_de_dia():
    r = Reloj(86400 * 100 + 10)
    p = Presupuesto(1000, r)
    p.comprobar()
    p.anotar(1200)
    with pytest.raises(LimiteSuperado):
        p.comprobar()
    r.t = 86400 * 101 + 1
    p.comprobar()


# ---------------------------------------------------------------- 2
@pytest.fixture
def api():
    with ApiSimulada(clave=CLAVE) as a:
        yield a


def cliente_de(api, clave=CLAVE):
    return anthropic.Anthropic(api_key=clave, base_url=api.url,
                               max_retries=0)


def test_sdk_envia_cabeceras_y_recibe_texto(api):
    r = cliente_de(api).messages.create(
        model="claude-sonnet-5-5", max_tokens=100,
        messages=[{"role": "user", "content": "Hola"}])
    assert r.content[0].type == "text"
    assert r.stop_reason == "end_turn"
    cab = api.cabeceras[-1]
    assert cab["clave_correcta"]             # Authorization: Bearer
    assert cab["anthropic-version"]          # el SDK la pone
    assert r.usage.input_tokens > 0


def test_sdk_errores_documentados(api):
    with pytest.raises(anthropic.AuthenticationError):
        cliente_de(api, "sk-mala").messages.create(
            model="claude-sonnet-5-5", max_tokens=10,
            messages=[{"role": "user", "content": "x"}])
    with pytest.raises(anthropic.NotFoundError):
        cliente_de(api).messages.create(
            model="claude-sonnet-9", max_tokens=10,
            messages=[{"role": "user", "content": "x"}])
    with pytest.raises(anthropic.BadRequestError):
        cliente_de(api).messages.create(
            model="claude-sonnet-5-5", max_tokens=10,
            tool_choice={"type": "any"},
            tools=[{"name": "t", "description": "d",
                    "input_schema": {"type": "object"}}],
            messages=[{"role": "user", "content": "x"}])


def test_flujo_sse_con_el_sdk(api):
    with cliente_de(api).messages.stream(
            model="claude-sonnet-5-5", max_tokens=200,
            messages=[{"role": "user", "content": "Cuenta hasta tres"}]
    ) as s:
        trozos = list(s.text_stream)
        final = s.get_final_message()
    assert len(trozos) > 1
    assert "".join(trozos) == final.content[0].text
    assert final.usage.output_tokens > 0


def test_el_sdk_reintenta_un_529(api):
    api.fallos = [529]
    c = anthropic.Anthropic(api_key=CLAVE, base_url=api.url,
                            max_retries=2)
    r = c.messages.create(model="claude-sonnet-5-5", max_tokens=50,
                          messages=[{"role": "user", "content": "x"}])
    assert r.content[0].text.startswith("Respuesta simulada")


# ---------------------------------------------------------------- 3
class Oido:
    def transcribir(self, muestras, fs):
        return "qué hora es"


class Voz:
    def sintetizar(self, texto):
        t = np.arange(22050) / 22050
        return 22050, (8000 * np.sin(2 * np.pi * 300 * t)).astype("<i2")


@pytest.fixture
def pasarela(api):
    cfg = Config(dispositivos=[
        Dispositivo("cocina", "tok-cocina", por_minuto=60, rafaga=3,
                    tokens_dia=100_000),
        Dispositivo("tacaño", "tok-tacano", por_minuto=60, rafaga=10,
                    tokens_dia=30),
        Dispositivo("voz", "tok-voz", por_minuto=60, rafaga=10,
                    tokens_dia=100_000)])
    p = Pasarela(cfg, cliente_de(api), Oido(), Voz())
    srv = servir(p, 0, "127.0.0.1")
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield p, f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def post(url, datos: bytes, token="tok-cocina", tipo="application/json"):
    req = urllib.request.Request(url, data=datos, method="POST", headers={
        "Authorization": f"Bearer {token}", "Content-Type": tipo})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def pregunta(texto):
    return json.dumps({"texto": texto}).encode()


def test_preguntar_y_la_clave_no_sale(pasarela, api):
    p, url = pasarela
    cod, _, cuerpo = post(url + "/v1/preguntar", pregunta("¿Qué es I2C?"))
    assert cod == 200
    d = json.loads(cuerpo)
    assert "I2C" in d["respuesta"] and d["coste_usd"] > 0
    assert CLAVE not in cuerpo.decode()
    enviado = api.peticiones[-1]
    assert enviado["model"] == "claude-sonnet-5-5"
    assert enviado["max_tokens"] == 300 and "system" in enviado
    assert p.registro[-1]["dispositivo"] == "cocina"


def test_token_malo_cuerpo_grande_y_json_malo(pasarela):
    _, url = pasarela
    assert post(url + "/v1/preguntar", pregunta("x"), "otro")[0] == 401
    assert post(url + "/v1/preguntar", pregunta("x"), "")[0] == 401
    grande = b"\xff\xd8" + bytes(500_000)
    assert post(url + "/v1/imagen", grande, tipo="image/jpeg")[0] == 413
    assert post(url + "/v1/preguntar", b"no es json")[0] == 400
    assert post(url + "/v1/preguntar", pregunta("a" * 501))[0] == 400


def test_limite_por_minuto_da_429_con_retry_after(pasarela):
    _, url = pasarela
    for _ in range(3):
        assert post(url + "/v1/preguntar", pregunta("hola"))[0] == 200
    cod, cab, _ = post(url + "/v1/preguntar", pregunta("hola"))
    assert cod == 429 and int(cab["Retry-After"]) >= 1


def test_presupuesto_de_tokens_agotado(pasarela):
    _, url = pasarela
    ok = post(url + "/v1/preguntar", pregunta("hola"), "tok-tacano")
    assert ok[0] == 200            # gasta más de 30 tokens
    cod, _, cuerpo = post(url + "/v1/preguntar", pregunta("hola"),
                          "tok-tacano")
    assert cod == 429 and "presupuesto" in cuerpo.decode()


def test_flujo_hacia_el_esp32(pasarela):
    _, url = pasarela
    cod, cab, cuerpo = post(url + "/v1/preguntar?flujo=1",
                            pregunta("Explica el bus SPI"))
    assert cod == 200 and cab["Content-Type"] == "text/event-stream"
    trozos, fin = [], None
    for ev in cuerpo.decode().split("\n\n"):
        if ev.startswith("data: "):
            trozos.append(json.loads(ev[6:])["t"])
        elif ev.startswith("event: fin"):
            fin = json.loads(ev.split("data: ", 1)[1])
    assert "".join(trozos).startswith("Respuesta simulada a: Explica")
    assert fin["salida"] > 0 and fin["coste_usd"] > 0


def test_imagen_jpeg_llega_como_bloque_base64(pasarela, api):
    _, url = pasarela
    jpeg = b"\xff\xd8\xff\xe0" + bytes(100) + b"\xff\xd9"
    cod, _, cuerpo = post(url + "/v1/imagen?pregunta=Qu%C3%A9%20ves",
                          jpeg, tipo="image/jpeg")
    assert cod == 200 and "Veo 1 imagen" in json.loads(cuerpo)["respuesta"]
    bloque = api.peticiones[-1]["messages"][0]["content"][0]
    assert bloque["source"]["media_type"] == "image/jpeg"
    assert base64.b64decode(bloque["source"]["data"]) == jpeg
    png = b"\x89PNG" + bytes(10)
    assert post(url + "/v1/imagen", png, tipo="image/png")[0] == 415


def tono(segundos=1.0, amplitud=6000):
    t = np.arange(int(16000 * segundos)) / 16000
    return voz.escribir_wav((amplitud * np.sin(2 * np.pi * 440 * t))
                            .astype("<i2"))


def test_voz_texto_silencio_y_audio(pasarela):
    _, url = pasarela
    cod, _, cuerpo = post(url + "/v1/voz", tono(), tipo="audio/wav", token="tok-voz")
    d = json.loads(cuerpo)
    assert cod == 200 and d["oido"] == "qué hora es"
    silencio = voz.escribir_wav(np.zeros(16000, "<i2"))
    assert post(url + "/v1/voz", silencio, tipo="audio/wav", token="tok-voz")[0] == 422
    assert post(url + "/v1/voz", b"RIFFmalo", tipo="audio/wav", token="tok-voz")[0] == 422
    cod, cab, wav = post(url + "/v1/voz?audio=1", tono(), tipo="audio/wav", token="tok-voz")
    assert cod == 200 and cab["Content-Type"] == "audio/wav"
    fs, x = voz.leer_wav(wav)
    assert fs == 16000 and len(x) == 16000   # 1 s de 22 050 → 16 000
    assert len(wav) == 44 + 2 * 16000


def test_nivel_dbfs_de_un_seno():
    t = np.arange(16000) / 16000
    x = (32767 * np.sin(2 * np.pi * 1000 * t)).astype("<i2")
    assert voz.nivel_dbfs(x) == pytest.approx(-3.01, abs=0.02)


def test_errores_de_la_api_llegan_como_502(pasarela, api):
    _, url = pasarela
    api.fallos = [500]
    cod, _, cuerpo = post(url + "/v1/preguntar", pregunta("hola"))
    assert cod == 502 and CLAVE not in cuerpo.decode()
