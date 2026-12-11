"""Servidor que imita la API de Messages de Anthropic (capítulo 71).

Sirve para probar la pasarela y el uso de herramientas sin clave y sin
gastar: responde a POST /v1/messages con el formato documentado en
https://platform.claude.com/docs/en/api/messages y, con "stream": true,
con los eventos SSE de
https://platform.claude.com/docs/en/build-with-claude/streaming
(message_start, content_block_start, ping, content_block_delta,
content_block_stop, message_delta y message_stop).

No es un modelo: contesta con reglas fijas. Los tokens se estiman con
4 caracteres por token, una aproximación que solo sirve para las
pruebas. Uso desde una prueba:

    with ApiSimulada(clave="sk-prueba") as api:
        cliente = anthropic.Anthropic(api_key="sk-prueba",
                                      base_url=api.url)

Uso a mano: python -m llm.api_simulada --puerto 8765
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import re
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODELOS = {"claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"}
_ids = itertools.count(1)


def _tokens(texto: str) -> int:
    return max(1, math.ceil(len(texto) / 4))


def _ultimo_usuario(mensajes: list) -> tuple[str, list]:
    """Texto y bloques del último mensaje del usuario."""
    contenido = mensajes[-1]["content"]
    if isinstance(contenido, str):
        return contenido, [{"type": "text", "text": contenido}]
    texto = " ".join(b.get("text", "") for b in contenido
                     if b.get("type") == "text")
    return texto, contenido


class ApiSimulada:
    """Servidor en 127.0.0.1 y un puerto libre, en su propio hilo."""

    def __init__(self, clave: str | None = None, puerto: int = 0):
        self.clave = clave
        self.peticiones: list[dict] = []    # cuerpos recibidos
        self.cabeceras: list[dict] = []     # cabeceras recibidas
        self.guion: list[dict] = []         # respuestas programadas
        self.fallos: list[int] = []         # códigos de error a dar
        # reglas: expresión → (herramienta, entrada) si hay tools
        self.reglas: list[tuple[str, str, dict]] = []
        api = self

        class Manejador(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):  # silencio en las pruebas
                pass

            def do_POST(self):
                api._atender(self)

        self.servidor = ThreadingHTTPServer(("127.0.0.1", puerto),
                                            Manejador)
        self.puerto = self.servidor.server_address[1]
        self.url = f"http://127.0.0.1:{self.puerto}"
        self._hilo = threading.Thread(
            target=self.servidor.serve_forever, daemon=True)

    def __enter__(self):
        self._hilo.start()
        return self

    def __exit__(self, *exc):
        self.servidor.shutdown()
        self.servidor.server_close()

    # ---------------------------------------------------------------
    def _error(self, h, codigo, tipo, texto, extra=None):
        cuerpo = json.dumps({"type": "error",
                             "error": {"type": tipo, "message": texto}})
        h.send_response(codigo)
        h.send_header("Content-Type", "application/json")
        for k, v in (extra or {}).items():
            h.send_header(k, v)
        h.send_header("Content-Length", str(len(cuerpo)))
        h.end_headers()
        h.wfile.write(cuerpo.encode())

    def _atender(self, h):
        largo = int(h.headers.get("Content-Length", 0))
        crudo = h.rfile.read(largo)
        if h.path.split("?")[0] != "/v1/messages":
            return self._error(h, 404, "not_found_error", "ruta")
        # Se guardan las cabeceras sin el valor de Authorization: en un
        # PC con credenciales podría llevar un token de verdad.
        self.cabeceras.append({k.lower(): ("(oculta)"
                               if k.lower() == "authorization" else v)
                               for k, v in h.headers.items()})
        # «Authorization: Bearer <clave>» o, la forma antigua, x-api-key
        # (https://platform.claude.com/docs/en/api/overview)
        aut = h.headers.get("Authorization", "")
        dada = aut.removeprefix("Bearer ") or h.headers.get("x-api-key",
                                                            "")
        self.cabeceras[-1]["clave_correcta"] = dada == self.clave
        if self.clave and dada != self.clave:
            return self._error(h, 401, "authentication_error",
                               "invalid authentication")
        if not h.headers.get("anthropic-version"):
            return self._error(h, 400, "invalid_request_error",
                               "anthropic-version header is required")
        if self.fallos:
            codigo = self.fallos.pop(0)
            tipo = {429: "rate_limit_error",
                    529: "overloaded_error"}.get(codigo, "api_error")
            return self._error(h, codigo, tipo, "fallo simulado",
                               {"retry-after": "0"})
        try:
            cuerpo = json.loads(crudo)
        except ValueError:
            return self._error(h, 400, "invalid_request_error", "json")
        self.peticiones.append(cuerpo)
        problema = self._validar(cuerpo)
        if problema:
            codigo = 404 if problema.startswith("model") else 400
            tipo = ("not_found_error" if codigo == 404
                    else "invalid_request_error")
            return self._error(h, codigo, tipo, problema)
        mensaje = self._responder(cuerpo)
        if cuerpo.get("stream"):
            self._emitir_sse(h, mensaje)
        else:
            datos = json.dumps(mensaje).encode()
            h.send_response(200)
            h.send_header("Content-Type", "application/json")
            h.send_header("Content-Length", str(len(datos)))
            h.end_headers()
            h.wfile.write(datos)

    @staticmethod
    def _validar(c: dict) -> str | None:
        if c.get("model") not in MODELOS:
            return f"model: {c.get('model')}"
        if not isinstance(c.get("max_tokens"), int):
            return "max_tokens: Field required"
        msgs = c.get("messages")
        if not isinstance(msgs, list) or not msgs:
            return "messages: Field required"
        if msgs[0].get("role") != "user":
            return "messages: first message must use the user role"
        for k in ("temperature", "top_p", "top_k"):   # API 2026-10-21
            if k in c:
                return f"{k}: not supported"
        tc = (c.get("tool_choice") or {}).get("type")
        if tc in ("any", "tool"):
            return "tool_choice: any/tool not supported for this model"
        for m in msgs:
            if isinstance(m["content"], list):
                for b in m["content"]:
                    if b.get("type") == "image":
                        s = b.get("source", {})
                        if s.get("media_type") not in ("image/jpeg",
                                                       "image/png",
                                                       "image/gif",
                                                       "image/webp"):
                            return "image: unsupported media_type"
        return None

    def _responder(self, c: dict) -> dict:
        texto, bloques = _ultimo_usuario(c["messages"])
        if self.guion:
            contenido = self.guion.pop(0)["content"]
        else:
            contenido = self._por_reglas(c, texto, bloques)
        parada = ("tool_use" if any(b["type"] == "tool_use"
                                    for b in contenido) else "end_turn")
        salida = sum(_tokens(b.get("text", json.dumps(b.get("input"))))
                     for b in contenido)
        if salida > c["max_tokens"]:
            parada = "max_tokens"
        entrada = _tokens(json.dumps(c["messages"])
                          + json.dumps(c.get("system", ""))
                          + json.dumps(c.get("tools", [])))
        return {"id": f"msg_simulado_{next(_ids)}", "type": "message",
                "role": "assistant", "model": c["model"],
                "content": contenido, "stop_reason": parada,
                "stop_sequence": None,
                "usage": {"input_tokens": entrada,
                          "output_tokens": salida}}

    def _por_reglas(self, c, texto, bloques) -> list[dict]:
        resultados = [b for b in bloques
                      if b.get("type") == "tool_result"]
        if resultados:
            r = resultados[-1]
            mal = r.get("is_error")
            return [{"type": "text",
                     "text": ("No he podido: " if mal else "Hecho: ")
                     + str(r.get("content"))}]
        if c.get("tools"):
            nombres = {t["name"] for t in c["tools"]}
            for patron, herr, entrada in self.reglas:
                if herr in nombres and re.search(patron, texto, re.I):
                    return [{"type": "tool_use",
                             "id": f"toolu_simulado_{next(_ids)}",
                             "name": herr, "input": entrada}]
        imagenes = sum(1 for b in bloques if b.get("type") == "image")
        if imagenes:
            return [{"type": "text",
                     "text": f"Veo {imagenes} imagen(es). "
                             f"{texto[:60]}"}]
        return [{"type": "text",
                 "text": f"Respuesta simulada a: {texto[:80]}"}]

    def _emitir_sse(self, h, m: dict) -> None:
        h.send_response(200)
        h.send_header("Content-Type", "text/event-stream")
        h.send_header("Cache-Control", "no-cache")
        h.send_header("Connection", "close")
        h.end_headers()
        h.close_connection = True

        def ev(nombre, datos):
            h.wfile.write(f"event: {nombre}\ndata: {json.dumps(datos)}"
                          "\n\n".encode())
            h.wfile.flush()

        inicio = dict(m, content=[], stop_reason=None,
                      usage={"input_tokens": m["usage"]["input_tokens"],
                             "output_tokens": 1})
        ev("message_start", {"type": "message_start",
                             "message": inicio})
        for i, b in enumerate(m["content"]):
            if b["type"] == "text":
                ev("content_block_start",
                   {"type": "content_block_start", "index": i,
                    "content_block": {"type": "text", "text": ""}})
                ev("ping", {"type": "ping"})
                for trozo in re.findall(r"\S+\s*", b["text"]):
                    ev("content_block_delta",
                       {"type": "content_block_delta", "index": i,
                        "delta": {"type": "text_delta", "text": trozo}})
            else:
                ev("content_block_start",
                   {"type": "content_block_start", "index": i,
                    "content_block": dict(b, input={})})
                js = json.dumps(b["input"])
                for k in range(0, len(js), 8):
                    ev("content_block_delta",
                       {"type": "content_block_delta", "index": i,
                        "delta": {"type": "input_json_delta",
                                  "partial_json": js[k:k + 8]}})
            ev("content_block_stop", {"type": "content_block_stop",
                                      "index": i})
        ev("message_delta", {"type": "message_delta",
                             "delta": {"stop_reason": m["stop_reason"],
                                       "stop_sequence": None},
                             "usage": {"output_tokens":
                                       m["usage"]["output_tokens"]}})
        ev("message_stop", {"type": "message_stop"})


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--puerto", type=int, default=8765)
    p.add_argument("--clave", default=None)
    a = p.parse_args()
    api = ApiSimulada(a.clave, a.puerto)
    api.reglas.append((r"encien|enciend", "luz", {"encendida": True}))
    print(f"API simulada en {api.url}/v1/messages (Ctrl+C para salir)")
    try:
        api.servidor.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
