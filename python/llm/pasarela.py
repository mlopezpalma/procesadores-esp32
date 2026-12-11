"""Pasarela entre los ESP32 y la API de Claude (capítulo 71).

La clave de la API solo vive aquí, en la variable de entorno
ANTHROPIC_API_KEY del PC o del servidor. Cada ESP32 lleva un token
propio, que se puede revocar sin tocar los demás, y unos límites:
peticiones por minuto y tokens por día. La pasarela registra el uso y
el coste de cada petición.

Rutas (todas POST salvo /v1/salud; cabecera
«Authorization: Bearer <token del dispositivo>»):
  /v1/preguntar         {"texto": "..."} → {"respuesta", tokens, coste}
  /v1/preguntar?flujo=1 lo mismo, como eventos SSE «data: {"t": ...}»
  /v1/imagen?pregunta=  cuerpo image/jpeg → {"respuesta", ...}
  /v1/voz[?audio=1]     cuerpo audio/wav → texto o WAV de respuesta
  /v1/orden             {"texto": "..."} → herramientas y MQTT

Uso: python -m llm.pasarela --config pasarela.json --puerto 8080
"""
from __future__ import annotations

import argparse
import base64
import hmac
import json
import os
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import anthropic

from . import precios, voz
from .limites import LimiteSuperado, Limitador

MAX_TEXTO = 500            # caracteres por pregunta
MAX_CUERPO = 400_000       # bytes de imagen o de audio


@dataclass
class Dispositivo:
    nombre: str
    token: str
    por_minuto: float = 6
    rafaga: float = 3
    tokens_dia: int = 50_000


@dataclass
class Config:
    dispositivos: list[Dispositivo]
    modelo: str = "claude-sonnet-5-5"
    max_tokens: int = 300
    sistema: str = ("Contestas a una placa ESP32 con una pantalla "
                    "pequeña: en español, sin formato y en menos de "
                    "60 palabras.")
    placas_mqtt: list[str] = field(default_factory=list)

    @staticmethod
    def cargar(ruta: str) -> "Config":
        d = json.loads(open(ruta, encoding="utf-8").read())
        d["dispositivos"] = [Dispositivo(**x)
                             for x in d["dispositivos"]]
        return Config(**d)


class ErrorHttp(Exception):
    def __init__(self, codigo: int, texto: str, cabeceras=None):
        super().__init__(texto)
        self.codigo, self.texto = codigo, texto
        self.cabeceras = cabeceras or {}


class Pasarela:
    def __init__(self, cfg: Config, cliente=None, transcriptor=None,
                 sintetizador=None, ordenes=None):
        self.cfg = cfg
        # Sin argumentos, el SDK lee ANTHROPIC_API_KEY del entorno
        self.cliente = cliente or anthropic.Anthropic()
        self.transcriptor = transcriptor
        self.sintetizador = sintetizador
        self.ordenes = ordenes
        self.limites = {d.token: Limitador(d.por_minuto, d.rafaga,
                                           d.tokens_dia)
                        for d in cfg.dispositivos}
        self.nombres = {d.token: d.nombre for d in cfg.dispositivos}
        self.registro: list[dict] = []
        self._cerrojo = threading.Lock()

    # --- seguridad y contabilidad ----------------------------------
    def autenticar(self, cabecera: str | None) -> str:
        """Devuelve el token si es de un dispositivo dado de alta."""
        token = (cabecera or "").removeprefix("Bearer ").strip()
        for t in self.limites:   # comparación de tiempo constante
            if token and hmac.compare_digest(t, token):
                return t
        raise ErrorHttp(401, "token de dispositivo no válido")

    def anotar(self, token, ruta, entrada, salida, ms) -> dict:
        c = precios.coste(self.cfg.modelo, entrada, salida)
        self.limites[token].anotar(entrada + salida)
        fila = {"t": time.time(), "dispositivo": self.nombres[token],
                "ruta": ruta, "entrada": entrada, "salida": salida,
                "coste_usd": round(c, 6), "ms": ms}
        with self._cerrojo:
            self.registro.append(fila)
        return fila

    # --- llamadas al modelo ----------------------------------------
    def _mensaje(self, contenido) -> tuple[str, int, int]:
        r = self.cliente.messages.create(
            model=self.cfg.modelo, max_tokens=self.cfg.max_tokens,
            system=self.cfg.sistema,
            messages=[{"role": "user", "content": contenido}])
        texto = " ".join(b.text for b in r.content if b.type == "text")
        u = r.usage
        return texto.strip(), u.input_tokens, u.output_tokens

    def preguntar(self, texto: str):
        return self._mensaje(texto)

    def imagen(self, jpeg: bytes, pregunta: str):
        if not jpeg.startswith(b"\xff\xd8"):
            raise ErrorHttp(415, "la imagen debe ser JPEG")
        bloque = {"type": "image",
                  "source": {"type": "base64",
                             "media_type": "image/jpeg",
                             "data": base64.b64encode(jpeg).decode()}}
        return self._mensaje([bloque, {"type": "text",
                                       "text": pregunta}])

    def flujo(self, texto: str):
        """Generador de trozos de texto; al final, (entrada, salida)."""
        with self.cliente.messages.stream(
                model=self.cfg.modelo, max_tokens=self.cfg.max_tokens,
                system=self.cfg.sistema,
                messages=[{"role": "user", "content": texto}]) as s:
            for trozo in s.text_stream:
                yield trozo
            final = s.get_final_message()
        yield (final.usage.input_tokens, final.usage.output_tokens)


def _texto_de(cuerpo: bytes) -> str:
    try:
        texto = str(json.loads(cuerpo)["texto"]).strip()
    except (ValueError, KeyError, TypeError):
        raise ErrorHttp(400, 'el cuerpo debe ser {"texto": "..."}')
    if not texto or len(texto) > MAX_TEXTO:
        raise ErrorHttp(400, f"texto vacío o de más de {MAX_TEXTO}")
    return texto


def manejador(p: Pasarela):
    class Manejador(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _json(self, codigo, datos, cabeceras=None):
            b = json.dumps(datos, ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type",
                             "application/json; charset=utf-8")
            for k, v in (cabeceras or {}).items():
                self.send_header(k, v)
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/v1/salud":
                return self._json(200, {"ok": True})
            self._json(404, {"error": "ruta"})

        def do_POST(self):
            try:
                self._post()
            except ErrorHttp as e:
                self.close_connection = True   # puede quedar cuerpo
                self._json(e.codigo, {"error": e.texto}, e.cabeceras)
            except anthropic.APIStatusError as e:
                self._json(502, {"error": f"API: {e.status_code}"})
            except anthropic.APIConnectionError:
                self._json(504, {"error": "sin conexión con la API"})

        def _post(self):
            url = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(url.query).items()}
            largo = int(self.headers.get("Content-Length", 0))
            if largo > MAX_CUERPO:
                raise ErrorHttp(413, "cuerpo demasiado grande")
            token = p.autenticar(self.headers.get("Authorization"))
            try:
                p.limites[token].entrar()
            except LimiteSuperado as e:
                raise ErrorHttp(429, e.motivo, {
                    "Retry-After": str(max(1, round(e.espera_s)))})
            cuerpo = self.rfile.read(largo)
            t0 = time.monotonic()
            ruta = url.path
            if ruta == "/v1/preguntar" and q.get("flujo") == "1":
                return self._flujo(token, _texto_de(cuerpo), t0)
            if ruta == "/v1/preguntar":
                r, e, s = p.preguntar(_texto_de(cuerpo))
                extra = {}
            elif ruta == "/v1/imagen":
                pregunta = q.get("pregunta", "Describe la imagen.")
                r, e, s = p.imagen(cuerpo, pregunta[:MAX_TEXTO])
                extra = {}
            elif ruta == "/v1/voz":
                return self._voz(token, cuerpo, q, t0)
            elif ruta == "/v1/orden":
                if p.ordenes is None:
                    raise ErrorHttp(503, "MQTT no configurado")
                res = p.ordenes.pedir(_texto_de(cuerpo))
                r, e, s = res.texto, res.entrada, res.salida
                extra = {"acciones": res.acciones,
                         "rechazos": res.rechazos}
            else:
                raise ErrorHttp(404, "ruta")
            fila = p.anotar(token, ruta, e, s,
                            round((time.monotonic() - t0) * 1000))
            self._json(200, {"respuesta": r, "entrada": e, "salida": s,
                             "coste_usd": fila["coste_usd"], **extra})

        def _flujo(self, token, texto, t0):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.close_connection = True
            for trozo in p.flujo(texto):
                if isinstance(trozo, tuple):
                    ms = round((time.monotonic() - t0) * 1000)
                    fila = p.anotar(token, "/v1/preguntar?flujo=1",
                                    *trozo, ms)
                    fin = {"entrada": trozo[0], "salida": trozo[1],
                           "coste_usd": fila["coste_usd"]}
                    self.wfile.write(b"event: fin\ndata: "
                                     + json.dumps(fin).encode()
                                     + b"\n\n")
                else:
                    d = json.dumps({"t": trozo}, ensure_ascii=False)
                    self.wfile.write(f"data: {d}\n\n".encode())
                self.wfile.flush()

        def _voz(self, token, wav, q, t0):
            if p.transcriptor is None:
                raise ErrorHttp(503, "sin transcriptor")
            try:
                x = voz.preparar_entrada(wav)
            except voz.AudioNoValido as err:
                raise ErrorHttp(422, str(err))
            oido = p.transcriptor.transcribir(x, voz.FS)
            if not oido:
                raise ErrorHttp(422, "no se entiende nada")
            r, e, s = p.preguntar(oido)
            fila = p.anotar(token, "/v1/voz", e, s,
                            round((time.monotonic() - t0) * 1000))
            if q.get("audio") == "1" and p.sintetizador:
                datos = voz.respuesta_en_wav(p.sintetizador, r)
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)
                return
            self._json(200, {"oido": oido, "respuesta": r, "entrada": e,
                             "salida": s,
                             "coste_usd": fila["coste_usd"]})

    return Manejador


def servir(p: Pasarela, puerto: int = 8080, host: str = "0.0.0.0"):
    return ThreadingHTTPServer((host, puerto), manejador(p))


def main() -> None:
    a = argparse.ArgumentParser(description="Pasarela LLM del libro")
    a.add_argument("--config", required=True)
    a.add_argument("--puerto", type=int, default=8080)
    a.add_argument("--mqtt", default="", help="host:puerto del broker")
    a.add_argument("--whisper", action="store_true",
                   help="transcripción local con faster-whisper")
    args = a.parse_args()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        raise SystemExit("define ANTHROPIC_API_KEY en el entorno")
    cfg = Config.cargar(args.config)
    cliente = anthropic.Anthropic()
    ordenes = None
    if args.mqtt:
        from .herramientas import Ordenes, PuenteMqtt
        host, puerto = args.mqtt.split(":")
        pm = PuenteMqtt(host, int(puerto), cfg.placas_mqtt)
        ordenes = Ordenes(cliente, cfg.modelo, cfg.placas_mqtt,
                          pm.publicar, pm.estado)
    trans = voz.TranscriptorWhisper() if args.whisper else None
    srv = servir(Pasarela(cfg, cliente, trans, None, ordenes),
                 args.puerto)
    print(f"Pasarela en el puerto {args.puerto}")
    srv.serve_forever()


if __name__ == "__main__":
    main()
