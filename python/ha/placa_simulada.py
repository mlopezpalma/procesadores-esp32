"""Capítulo 62 — La placa 62a simulada en el PC, con la misma API.

REST y WebSocket en el mismo puerto, como en la placa. El saludo y
las tramas del WebSocket (RFC 6455) se hacen a mano en pocas líneas:
así se ve que un WebSocket empieza como una petición HTTP más.
    python -m ha.placa_simulada --puerto 8062 --ficha secreta
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import struct
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"   # RFC 6455, 1.3


def aceptar(clave: str) -> str:
    """Sec-WebSocket-Accept = base64(SHA-1(clave + GUID))."""
    return base64.b64encode(
        hashlib.sha1((clave + GUID).encode()).digest()).decode()


def trama(datos: bytes, opcode: int = 0x1) -> bytes:
    """Trama del servidor: FIN=1, sin máscara."""
    n = len(datos)
    if n < 126:
        cab = struct.pack("!BB", 0x80 | opcode, n)
    elif n < 65536:
        cab = struct.pack("!BBH", 0x80 | opcode, 126, n)
    else:
        cab = struct.pack("!BBQ", 0x80 | opcode, 127, n)
    return cab + datos


def leer_trama(f) -> tuple[int, bytes]:
    """Lee una trama del cliente (siempre enmascarada)."""
    b0, b1 = f.read(2)
    n = b1 & 0x7F
    if n == 126:
        n = struct.unpack("!H", f.read(2))[0]
    elif n == 127:
        n = struct.unpack("!Q", f.read(8))[0]
    mascara = f.read(4) if b1 & 0x80 else b"\0\0\0\0"
    datos = bytes(c ^ mascara[i % 4] for i, c in enumerate(f.read(n)))
    return b0 & 0x0F, datos


class PlacaSimulada:
    def __init__(self, ficha: str = "ficha-de-prueba", puerto: int = 0):
        self.ficha, self.rele, self.cambios = ficha, False, 0
        self.temp, self.rssi = 41.5, -58
        self.clientes: list = []          # (cerrojo, wfile) autenticados
        self.cerrojo = threading.Lock()
        self.http = ThreadingHTTPServer(("0.0.0.0", puerto),
                                        _manejador(self))
        self.http.daemon_threads = True
        self.puerto = self.http.server_address[1]
        self.host = f"127.0.0.1:{self.puerto}"

    def estado(self) -> str:
        return json.dumps({"tipo": "estado", "temp": self.temp,
                           "rele": self.rele, "rssi": self.rssi,
                           "cambios": self.cambios, "version": "1.0"},
                          separators=(",", ":"))   # como el snprintf

    def poner_rele(self, on: bool) -> None:
        if on == self.rele:
            return
        with self.cerrojo:
            self.rele, self.cambios = on, self.cambios + 1
            clientes = list(self.clientes)
        for c in clientes:                # aviso inmediato por /ws
            try:
                c.write(trama(self.estado().encode()))
                c.flush()
            except OSError:
                pass

    def pulsar(self) -> None:
        """Lo mismo que el pulsador de la placa."""
        self.poner_rele(not self.rele)

    def __enter__(self):
        threading.Thread(target=self.http.serve_forever,
                         daemon=True).start()
        return self

    def __exit__(self, *exc):
        self.http.shutdown()


def _manejador(placa: PlacaSimulada):
    class Manejador(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def _responder(self, codigo, texto, tipo="application/json"):
            datos = texto.encode()
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(datos)))
            self.end_headers()
            self.wfile.write(datos)

        def _autorizado(self) -> bool:
            if self.headers.get("Authorization") == f"Bearer {placa.ficha}":
                return True
            self._responder(401, "ficha", "text/plain")
            return False

        def do_GET(self):
            if self.path == "/ws" and "websocket" in \
                    self.headers.get("Upgrade", "").lower():
                return self._websocket()
            if self.path != "/api/estado":
                return self._responder(404, "no existe", "text/plain")
            if self._autorizado():
                self._responder(200, placa.estado())

        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            cuerpo = self.rfile.read(n).decode()
            if self.path != "/api/rele":
                return self._responder(404, "no existe", "text/plain")
            if not self._autorizado():
                return
            for valor, nuevo in (("TOGGLE", not placa.rele),
                                 ("ON", True), ("OFF", False)):
                if f'"{valor}"' in cuerpo:
                    placa.poner_rele(nuevo)
                    return self._responder(200, placa.estado())
            self._responder(400, "estado: ON|OFF|TOGGLE", "text/plain")

        def _websocket(self):
            self.send_response(101, "Switching Protocols")
            self.send_header("Upgrade", "websocket")
            self.send_header("Connection", "Upgrade")
            self.send_header("Sec-WebSocket-Accept",
                             aceptar(self.headers["Sec-WebSocket-Key"]))
            self.end_headers()
            self.wfile.flush()
            dentro = False
            try:
                while True:
                    op, datos = leer_trama(self.rfile)
                    if op == 0x8:                       # cerrar
                        self.wfile.write(trama(datos[:2], 0x8))
                        break
                    if op == 0x9:                       # ping → pong
                        self.wfile.write(trama(datos, 0xA))
                    elif op == 0x1 and not dentro:
                        m = json.loads(datos)
                        if m.get("tipo") == "auth" and \
                                m.get("ficha") == placa.ficha:
                            dentro = True
                            with placa.cerrojo:
                                placa.clientes.append(self.wfile)
                            self.wfile.write(trama(placa.estado().encode()))
                        else:                           # 4001: ficha
                            self.wfile.write(trama(
                                struct.pack("!H", 4001) + b"ficha", 0x8))
                            break
                    self.wfile.flush()
            except (OSError, ValueError):
                pass
            finally:
                with placa.cerrojo:
                    if self.wfile in placa.clientes:
                        placa.clientes.remove(self.wfile)
                self.close_connection = True
    return Manejador


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--puerto", type=int, default=8062)
    p.add_argument("--ficha", default="ficha-de-prueba")
    o = p.parse_args()
    with PlacaSimulada(o.ficha, o.puerto) as placa:
        print(f"placa simulada en http://0.0.0.0:{placa.puerto}; "
              "Intro conmuta el relé, Ctrl+C sale")
        try:
            while True:
                input()
                placa.pulsar()
                print(placa.estado())
        except (KeyboardInterrupt, EOFError):
            pass
