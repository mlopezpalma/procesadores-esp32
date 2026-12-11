"""ESP32 simulado: el otro extremo de cada transporte, sin placa.

PlacaSimulada imita la lógica de 57a y 57b (temperatura, LED y
periodo; mismas órdenes y mismas respuestas). Cada clase de abajo
la expone por un camino, en 127.0.0.1 y en puertos libres:

  SerieSimulada  pseudoterminal (pty, solo Linux y macOS): pyserial
                 abre su nombre (/dev/pts/N) como si fuera la placa
  MqttSimulada   cliente paho contra un broker (el de las pruebas)
  UdpSimulada    datagramas JSON a un puerto
  HttpSimulada   http.server con la API de 57b
  WsSimulada     servidor websockets con los mensajes de 41b
  CoapSimulada   servidor aiocoap con los recursos de 49d

    python -m esp32pc simular serie      # imprime el /dev/pts/N
"""
from __future__ import annotations

import json
import math
import os
import random
import threading
import time
import tty

from . import tramas
from .mensajes import CODIGOS, Medida, Orden


class PlacaSimulada:
    def __init__(self, ident: str = "sim001", periodo_ms: int = 100):
        self.id, self.periodo_ms, self.led = ident, periodo_ms, False
        self.t0 = time.monotonic()
        self.rng = random.Random(1)

    def t_ms(self) -> int:
        return int((time.monotonic() - self.t0) * 1000)

    def medida(self) -> Medida:
        t = self.t_ms() / 1000
        temp = 25 + 2 * math.sin(2 * math.pi * t / 60) \
            + self.rng.gauss(0, 0.05)
        return Medida(self.t_ms(), round(temp, 2), self.led, self.id)

    def ejecutar(self, texto: str) -> str:
        """Igual que ejecutar() de 57b."""
        try:
            o = Orden.de_texto(texto)
        except ValueError:
            return f"error {texto.strip()}"
        if o.codigo == "led":
            self.led = bool(o.valor)
        else:
            self.periodo_ms = o.valor
        return f"ok {o.codigo} {o.valor}"

    def ejecutar_binaria(self, cod: int, valor: int) -> int:
        """Igual que atender() de 57a: devuelve el código de error."""
        nombre = {v: k for k, v in CODIGOS.items()}.get(cod)
        if nombre is None:
            return 1
        r = self.ejecutar(f"{nombre} {valor}")
        return 0 if r.startswith("ok") else 1


class _ConHilos:
    def __init__(self, placa: PlacaSimulada | None):
        self.placa = placa or PlacaSimulada()
        self._parar = threading.Event()

    def _hilo(self, funcion) -> None:
        threading.Thread(target=funcion, daemon=True).start()

    def _cada_periodo(self, funcion) -> None:
        def bucle():
            while not self._parar.wait(self.placa.periodo_ms / 1000):
                funcion(self.placa.medida())
        self._hilo(bucle)

    def parar(self) -> None:
        self._parar.set()

    def __enter__(self):
        return self.arrancar()

    def __exit__(self, *exc) -> None:
        self.parar()


class SerieSimulada(_ConHilos):
    """basura: bytes que se envían antes, como el texto del arranque.
    error_cada: estropea un byte de una trama de cada N (0 = nunca)."""

    def __init__(self, placa=None, basura: bytes = b"",
                 error_cada: int = 0):
        super().__init__(placa)
        self.maestro, esclavo = os.openpty()
        tty.setraw(esclavo)                 # sin eco ni traducciones
        self.nombre = os.ttyname(esclavo)   # lo que abre pyserial
        self._esclavo = esclavo
        self.basura, self.error_cada = basura, error_cada
        self.enviadas = 0
        self._sec = 0
        self._cerrojo = threading.Lock()

    def _escribir(self, sec: int, datos: bytes) -> None:
        t = bytearray(tramas.trama(sec, datos))
        self.enviadas += 1
        if self.error_cada and self.enviadas % self.error_cada == 0:
            t[4] ^= 0x10                    # un bit cambiado
        with self._cerrojo:
            os.write(self.maestro, bytes(t))

    def _medir(self, m: Medida) -> None:
        self._sec = (self._sec + 1) & 0xFF
        self._escribir(self._sec, tramas.datos_medida(m))

    def _atender(self) -> None:
        d = tramas.Desentramador()
        while not self._parar.is_set():
            try:
                trozo = os.read(self.maestro, 256)
            except OSError:
                return
            for sec, datos in d.anadir(trozo):
                try:
                    cod, valor = tramas.orden(datos)
                    err = self.placa.ejecutar_binaria(cod, valor)
                except ValueError:
                    cod, valor, err = 0, 0, 2
                self._escribir(sec, tramas.datos_respuesta(cod, err,
                                                           valor))

    def arrancar(self) -> "SerieSimulada":
        if self.basura:
            os.write(self.maestro, self.basura)
        self._hilo(self._atender)
        self._cada_periodo(self._medir)
        return self

    def parar(self) -> None:
        super().parar()
        for fd in (self.maestro, self._esclavo):
            try:
                os.close(fd)
            except OSError:
                pass


class MqttSimulada(_ConHilos):
    def __init__(self, host: str, puerto: int, placa=None):
        super().__init__(placa)
        import paho.mqtt.client as mqtt
        self.base = f"esp32pc/{self.placa.id}"
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             client_id=f"esp32pc-{self.placa.id}")
        self.c.will_set(f"{self.base}/estado", "offline", 1, True)
        self.c.on_connect = lambda c, *a: (
            c.subscribe(f"{self.base}/orden", 1),
            c.publish(f"{self.base}/estado", "online", 1, True))
        self.c.on_message = lambda c, d, msg: c.publish(
            f"{self.base}/respuesta",
            self.placa.ejecutar(msg.payload.decode()), 1)
        self.host, self.puerto = host, puerto

    def arrancar(self) -> "MqttSimulada":
        self.c.connect(self.host, self.puerto, 15)
        self.c.loop_start()
        self._cada_periodo(lambda m: self.c.publish(
            f"{self.base}/medida", _json_57b(m), 0))
        return self

    def parar(self, limpio: bool = True) -> None:
        """limpio=False corta el socket sin DISCONNECT: el broker
        publica entonces el last will, como si la placa muriera."""
        super().parar()
        if limpio:
            self.c.publish(f"{self.base}/estado", "offline", 1, True)
            self.c.disconnect()
        else:
            self.c.socket().close()
        self.c.loop_stop()


def _json_57b(m: Medida) -> str:
    """Igual que medidaJson() de 57b: sin espacios."""
    return json.dumps({"id": m.id, "t_ms": m.t_ms, "temp": m.temp,
                       "led": int(m.led)}, separators=(",", ":"))


class UdpSimulada(_ConHilos):
    def __init__(self, puerto: int, host: str = "127.0.0.1",
                 placa=None):
        super().__init__(placa)
        import socket
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.destino = (host, puerto)

    def arrancar(self) -> "UdpSimulada":
        self._cada_periodo(lambda m: self.s.sendto(
            _json_57b(m).encode(), self.destino))
        return self


class HttpSimulada(_ConHilos):
    def __init__(self, puerto: int = 0, placa=None):
        super().__init__(placa)
        from http.server import BaseHTTPRequestHandler, \
            ThreadingHTTPServer
        placa_ = self.placa

        class Manejador(BaseHTTPRequestHandler):
            def log_message(self, *a):          # silencio
                pass

            def _enviar(self, cod, cuerpo, tipo):
                datos = cuerpo.encode()
                self.send_response(cod)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(datos)))
                self.end_headers()
                self.wfile.write(datos)

            def do_GET(self):
                if self.path == "/api/medida":
                    self._enviar(200, _json_57b(placa_.medida()),
                                 "application/json")
                else:
                    self._enviar(404, "no existe", "text/plain")

            def do_POST(self):
                n = int(self.headers.get("Content-Length", 0))
                texto = self.rfile.read(n).decode(errors="replace")
                if self.path != "/api/orden":
                    self._enviar(404, "no existe", "text/plain")
                    return
                r = placa_.ejecutar(texto)
                self._enviar(200 if r.startswith("ok") else 400, r,
                             "text/plain")

        self.srv = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
        self.puerto = self.srv.server_address[1]

    def arrancar(self) -> "HttpSimulada":
        self._hilo(self.srv.serve_forever)
        return self

    def parar(self) -> None:
        super().parar()
        self.srv.shutdown()
        self.srv.server_close()


class WsSimulada(_ConHilos):
    """Como 41b: empuja su estado y acepta {"led": true|false}."""

    def __init__(self, puerto: int = 0, placa=None):
        super().__init__(placa)
        from websockets.sync.server import serve
        self.srv = serve(self._atender, "127.0.0.1", puerto)
        self.puerto = self.srv.socket.getsockname()[1]

    def _atender(self, ws) -> None:
        def empujar():
            while not self._parar.wait(self.placa.periodo_ms / 1000):
                m = self.placa.medida()
                try:
                    ws.send(json.dumps({
                        "placa": m.id, "uptime_s": m.t_ms // 1000,
                        "temperatura": m.temp, "led": m.led}))
                except Exception:      # noqa: BLE001 - cliente fuera
                    return
        self._hilo(empujar)
        for texto in ws:
            try:
                d = json.loads(texto)
            except json.JSONDecodeError:
                continue
            if isinstance(d.get("led"), bool):
                self.placa.led = d["led"]

    def arrancar(self) -> "WsSimulada":
        self._hilo(self.srv.serve_forever)
        return self

    def parar(self) -> None:
        super().parar()
        self.srv.shutdown()


class CoapSimulada(_ConHilos):
    """Recursos de 49d: GET temp «25.00»; GET/PUT luz «0»/«1»."""

    def __init__(self, puerto: int = 0, placa=None):
        super().__init__(placa)
        import asyncio
        self.asyncio = asyncio
        self.bucle = asyncio.new_event_loop()
        self.puerto = puerto or _puerto_udp_libre()

    async def _iniciar(self) -> None:
        import aiocoap
        import aiocoap.resource as recurso
        placa = self.placa

        class Temp(recurso.Resource):
            async def render_get(self, peticion):
                return aiocoap.Message(
                    payload=f"{placa.medida().temp:.2f}".encode())

        class Luz(recurso.Resource):
            async def render_get(self, peticion):
                return aiocoap.Message(payload=b"1" if placa.led
                                       else b"0")

            async def render_put(self, peticion):
                if peticion.payload not in (b"0", b"1"):
                    return aiocoap.Message(code=aiocoap.BAD_REQUEST)
                placa.led = peticion.payload == b"1"
                return aiocoap.Message(code=aiocoap.CHANGED,
                                       payload=peticion.payload)

        raiz = recurso.Site()
        raiz.add_resource(["temp"], Temp())
        raiz.add_resource(["luz"], Luz())
        self.ctx = await aiocoap.Context.create_server_context(
            raiz, bind=("127.0.0.1", self.puerto))

    def arrancar(self) -> "CoapSimulada":
        self._hilo(self.bucle.run_forever)
        self.asyncio.run_coroutine_threadsafe(self._iniciar(),
                                              self.bucle).result(5)
        return self

    def parar(self) -> None:
        super().parar()
        self.asyncio.run_coroutine_threadsafe(
            self.ctx.shutdown(), self.bucle).result(5)
        self.bucle.call_soon_threadsafe(self.bucle.stop)


def _puerto_udp_libre() -> int:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
