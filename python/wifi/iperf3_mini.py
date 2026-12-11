"""Servidor iperf3 mínimo (solo TCP, un flujo, normal o inverso -R).

Es el mismo protocolo, paso a paso, que el del proyecto
proyectos/40b-iperf3-en-esp32: sirve para entenderlo y para probarlo
en el PC contra el iperf3 de verdad (python/tests/test_iperf3_mini.py).

Protocolo de control de iperf3 (un byte por estado):
  cliente -> 37 bytes de «cookie»
  servidor -> PARAM_EXCHANGE (9); cliente -> longitud (4 B) + JSON
  servidor -> CREATE_STREAMS (10); el cliente abre la conexión de
              datos y repite la cookie
  servidor -> TEST_START (1) y TEST_RUNNING (2); datos
  cliente -> TEST_END (4)
  servidor -> EXCHANGE_RESULTS (13); se cruzan los resultados en JSON
  servidor -> DISPLAY_RESULTS (14); cliente -> IPERF_DONE (16)

Uso: python iperf3_mini.py [puerto]
"""
from __future__ import annotations

import json
import select
import socket
import struct
import sys
import time

TEST_START, TEST_RUNNING, TEST_END = 1, 2, 4
PARAM_EXCHANGE, CREATE_STREAMS = 9, 10
EXCHANGE_RESULTS, DISPLAY_RESULTS, IPERF_DONE = 13, 14, 16
LARGO_COOKIE = 37
BLOQUE = 128 * 1024


def recibir_exacto(s: socket.socket, n: int) -> bytes:
    datos = b""
    while len(datos) < n:
        trozo = s.recv(n - len(datos))
        if not trozo:
            raise ConnectionError("el cliente cerró la conexión")
        datos += trozo
    return datos


def recibir_json(s: socket.socket) -> dict:
    (largo,) = struct.unpack("!I", recibir_exacto(s, 4))
    return json.loads(recibir_exacto(s, largo))


def enviar_json(s: socket.socket, obj: dict) -> None:
    datos = json.dumps(obj).encode()
    s.sendall(struct.pack("!I", len(datos)) + datos)


def una_prueba(escucha: socket.socket) -> dict:
    """Atiende a un cliente iperf3 y devuelve bytes, segundos y Mbit/s."""
    control, _ = escucha.accept()
    recibir_exacto(control, LARGO_COOKIE)
    control.sendall(bytes([PARAM_EXCHANGE]))
    parametros = recibir_json(control)
    inverso = bool(parametros.get("reverse"))
    control.sendall(bytes([CREATE_STREAMS]))
    datos, _ = escucha.accept()
    recibir_exacto(datos, LARGO_COOKIE)
    control.sendall(bytes([TEST_START]))
    control.sendall(bytes([TEST_RUNNING]))
    total, t0, bloque = 0, time.monotonic(), b"\0" * BLOQUE
    datos.setblocking(False)
    while True:
        listos, escribibles, _ = select.select(
            [control] + ([] if inverso else [datos]),
            [datos] if inverso else [], [], 1.0)
        if control in listos:
            estado = control.recv(1)
            if not estado or estado[0] == TEST_END:
                break
        if datos in listos:
            try:
                trozo = datos.recv(BLOQUE)
            except BlockingIOError:
                trozo = None
            if trozo:
                total += len(trozo)
        if datos in escribibles:
            try:
                total += datos.send(bloque)
            except (BlockingIOError, BrokenPipeError):
                pass
    segundos = time.monotonic() - t0
    control.sendall(bytes([EXCHANGE_RESULTS]))
    recibir_json(control)                      # resultados del cliente
    enviar_json(control, {
        "cpu_util_total": 0, "cpu_util_user": 0, "cpu_util_system": 0,
        "sender_has_retransmits": 0,
        "streams": [{"id": 1, "bytes": total, "retransmits": 0,
                     "jitter": 0, "errors": 0, "packets": 0,
                     "start_time": 0, "end_time": segundos}]})
    control.sendall(bytes([DISPLAY_RESULTS]))
    try:
        control.recv(1)                        # IPERF_DONE
    except OSError:
        pass
    datos.close()
    control.close()
    return {"bytes": total, "segundos": segundos, "inverso": inverso,
            "mbit_s": total * 8 / segundos / 1e6}


def servidor(puerto: int = 5201) -> socket.socket:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", puerto))
    s.listen(2)
    return s


if __name__ == "__main__":
    escucha = servidor(int(sys.argv[1]) if len(sys.argv) > 1 else 5201)
    while True:
        r = una_prueba(escucha)
        print(f"{r['bytes']} B en {r['segundos']:.2f} s: "
              f"{r['mbit_s']:.1f} Mbit/s".replace(".", ","))
