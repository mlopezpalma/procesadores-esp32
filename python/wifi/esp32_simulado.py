"""ESP32 simulado para probar sockets_esp32.py sin placa.

Imita el protocolo del proyecto 40a-sockets-tcp-udp: servidor TCP de
órdenes por líneas, anuncio UDP periódico y respuesta al grupo
multicast. Los puertos y direcciones se pueden cambiar para las
pruebas (todo en 127.0.0.1).
"""
from __future__ import annotations

import socket
import socketserver
import threading
import time

from sockets_esp32 import unirse_grupo


class Esp32Simulado:
    def __init__(self, nombre: str = "placa-SIM0", ip: str = "127.0.0.1",
                 puerto_tcp: int = 0, destino_anuncio=None,
                 grupo=None, interfaz: str = "127.0.0.1"):
        self.nombre, self.ip, self.led = nombre, ip, False
        self.t0 = time.monotonic()
        sim = self

        class Manejador(socketserver.StreamRequestHandler):
            def handle(self):
                for linea in self.rfile:
                    texto = linea.decode().strip().upper()
                    if texto.startswith("ADIOS"):
                        return
                    self.wfile.write((sim.atender(texto) + "\n").encode())

        socketserver.ThreadingTCPServer.allow_reuse_address = True
        self.tcp = socketserver.ThreadingTCPServer((ip, puerto_tcp),
                                                   Manejador)
        self.tcp.daemon_threads = True
        self.puerto_tcp = self.tcp.server_address[1]
        self.destino_anuncio = destino_anuncio
        self.grupo, self.interfaz = grupo, interfaz
        self._parar = threading.Event()
        self._hilos: list[threading.Thread] = []

    def atender(self, orden: str) -> str:
        """Mismas respuestas que atender() en main.cpp."""
        if orden == "HOLA":
            return f"HOLA {self.nombre}"
        if orden in ("LED 1", "LED 0"):
            self.led = orden.endswith("1")
            return f"OK LED {int(self.led)}"
        if orden == "ESTADO":
            t_ms = int((time.monotonic() - self.t0) * 1000)
            return f"t_ms={t_ms} rssi=-55 led={int(self.led)}"
        return "ERROR orden"

    def _anunciar(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        while not self._parar.is_set():
            msg = f"ESP32 {self.nombre} {self.ip} {self.puerto_tcp}"
            s.sendto(msg.encode(), self.destino_anuncio)
            self._parar.wait(0.2)
        s.close()

    def _responder_grupo(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("", self.grupo[1]))
        unirse_grupo(s, self.grupo[0], self.interfaz)
        s.settimeout(0.2)
        while not self._parar.is_set():
            try:
                datos, origen = s.recvfrom(64)
            except socket.timeout:
                continue
            if datos.startswith(b"QUIEN"):
                s.sendto(f"AQUI {self.nombre} {self.ip}".encode(), origen)
        s.close()

    def arrancar(self) -> "Esp32Simulado":
        funciones = [self.tcp.serve_forever]
        if self.destino_anuncio:
            funciones.append(self._anunciar)
        if self.grupo:
            funciones.append(self._responder_grupo)
        for f in funciones:
            h = threading.Thread(target=f, daemon=True)
            h.start()
            self._hilos.append(h)
        return self

    def parar(self) -> None:
        self._parar.set()
        self.tcp.shutdown()
        self.tcp.server_close()
