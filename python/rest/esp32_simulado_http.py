"""Servidor HTTP que imita la API REST del ESP32 (capítulo 41).

Solo usa la biblioteca estándar (http.server), así que funciona igual
en Linux, Windows y macOS sin instalar nada. Rutas:
  GET  /api/estado           estado como el del proyecto 41b
  POST /api/led              {"encendido": true|false}
  POST /api/medidas          guarda lo que envía el proyecto 41a
  GET  /api/medidas          devuelve lo guardado
  GET  /ota/version.json     versión publicada para el proyecto 41c
  GET  /ota/firmware.bin     el firmware (si se ha indicado uno)

Uso: python esp32_simulado_http.py [puerto] [firmware.bin version]
"""
from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Estado:
    def __init__(self, firmware: Path | None = None, version: str = ""):
        self.t0 = time.monotonic()
        self.led = False
        self.medidas: list[dict] = []
        self.firmware, self.version = firmware, version
        self.cerrojo = threading.Lock()


def crear_servidor(puerto: int = 8000, firmware: Path | None = None,
                   version: str = "") -> ThreadingHTTPServer:
    estado = Estado(firmware, version)

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, *args):          # silencio en las pruebas
            pass

        def responder(self, codigo: int, obj) -> None:
            cuerpo = json.dumps(obj).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)

        def leer_json(self):
            largo = int(self.headers.get("Content-Length", 0))
            try:
                return json.loads(self.rfile.read(largo) or b"null")
            except json.JSONDecodeError:
                return None

        def do_GET(self):
            if self.path == "/api/estado":
                self.responder(200, {
                    "placa": "placa-sim",
                    "uptime_s": int(time.monotonic() - estado.t0),
                    "rssi": -55, "led": estado.led,
                    "temperatura": 41.5, "clientes_ws": 0})
            elif self.path == "/api/medidas":
                with estado.cerrojo:
                    self.responder(200, list(estado.medidas))
            elif self.path == "/ota/version.json":
                host = self.headers.get("Host", "localhost")
                self.responder(200, {
                    "version": estado.version,
                    "url": f"http://{host}/ota/firmware.bin"})
            elif self.path == "/ota/firmware.bin" and estado.firmware:
                datos = estado.firmware.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type",
                                 "application/octet-stream")
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)
            else:
                self.responder(404, {"error": "no existe"})

        def do_POST(self):
            cuerpo = self.leer_json()
            if self.path == "/api/led":
                if not isinstance(cuerpo, dict) or \
                        not isinstance(cuerpo.get("encendido"), bool):
                    self.responder(400, {"error": "falta encendido"})
                    return
                estado.led = cuerpo["encendido"]
                self.responder(200, {"led": estado.led})
            elif self.path == "/api/medidas":
                if not isinstance(cuerpo, dict) or \
                        "temperatura" not in cuerpo:
                    self.responder(400, {"error": "falta temperatura"})
                    return
                with estado.cerrojo:
                    estado.medidas.append(cuerpo)
                    n = len(estado.medidas)
                self.responder(201, {"ok": True, "n": n})
            else:
                self.responder(404, {"error": "no existe"})

    servidor = ThreadingHTTPServer(("0.0.0.0", puerto), Manejador)
    servidor.estado = estado
    return servidor


if __name__ == "__main__":
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    fw = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    ver = sys.argv[3] if len(sys.argv) > 3 else ""
    print(f"escuchando en el puerto {puerto}")
    crear_servidor(puerto, fw, ver).serve_forever()
