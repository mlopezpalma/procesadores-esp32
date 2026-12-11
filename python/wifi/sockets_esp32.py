"""Cliente de PC para el proyecto 40a-sockets-tcp-udp.

- descubrir(): escucha los anuncios UDP por difusión («ESP32 nombre ip
  puerto») durante unos segundos y devuelve las placas encontradas.
- orden(): abre una conexión TCP, envía una orden por línea y devuelve
  la respuesta.
- quien_hay(): pregunta «QUIEN» al grupo multicast y recoge las
  respuestas unicast «AQUI nombre ip».

Funciona igual en Linux, Windows y macOS (solo usa socket). Uso:
    python sockets_esp32.py descubrir
    python sockets_esp32.py orden 192.168.1.50 "LED 1"
    python sockets_esp32.py quien
"""
from __future__ import annotations

import socket
import struct
import sys
import time

PUERTO_TCP = 3333
PUERTO_ANUNCIO = 3334
GRUPO, PUERTO_GRUPO = "239.10.0.1", 3335


def interpretar_anuncio(texto: str) -> dict | None:
    """«ESP32 placa-1A2B 192.168.1.50 3333» -> dict, o None."""
    partes = texto.split()
    if len(partes) != 4 or partes[0] != "ESP32":
        return None
    try:
        socket.inet_aton(partes[2])
        puerto = int(partes[3])
    except (OSError, ValueError):
        return None
    return {"nombre": partes[1], "ip": partes[2], "puerto": puerto}


def descubrir(segundos: float = 3.0, puerto: int = PUERTO_ANUNCIO,
              direccion: str = "") -> list[dict]:
    """Escucha anuncios durante «segundos»; una entrada por placa."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((direccion, puerto))
    s.settimeout(0.2)
    vistas: dict[str, dict] = {}
    fin = time.monotonic() + segundos
    try:
        while time.monotonic() < fin:
            try:
                datos, _ = s.recvfrom(256)
            except socket.timeout:
                continue
            placa = interpretar_anuncio(datos.decode(errors="replace"))
            if placa:
                vistas[placa["nombre"]] = placa
    finally:
        s.close()
    return sorted(vistas.values(), key=lambda p: p["nombre"])


def orden(ip: str, texto: str, puerto: int = PUERTO_TCP,
          espera: float = 3.0) -> str:
    """Envía una orden («HOLA», «LED 1», «ESTADO») y devuelve la línea
    de respuesta sin el salto de línea."""
    with socket.create_connection((ip, puerto), timeout=espera) as s:
        s.sendall(texto.encode() + b"\n")
        respuesta = b""
        while not respuesta.endswith(b"\n"):
            trozo = s.recv(256)
            if not trozo:
                break
            respuesta += trozo
        s.sendall(b"ADIOS\n")
    return respuesta.decode().strip()


def quien_hay(segundos: float = 2.0, grupo: str = GRUPO,
              puerto: int = PUERTO_GRUPO,
              interfaz: str = "0.0.0.0") -> list[str]:
    """Envía «QUIEN» al grupo multicast y devuelve las respuestas."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
    s.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_IF,
                 socket.inet_aton(interfaz))
    s.settimeout(0.2)
    s.sendto(b"QUIEN", (grupo, puerto))
    respuestas = []
    fin = time.monotonic() + segundos
    try:
        while time.monotonic() < fin:
            try:
                datos, _ = s.recvfrom(256)
            except socket.timeout:
                continue
            respuestas.append(datos.decode(errors="replace"))
    finally:
        s.close()
    return respuestas


def unirse_grupo(s: socket.socket, grupo: str, interfaz: str) -> None:
    """IGMP: pide a la tarjeta de red que deje pasar el grupo."""
    mreq = struct.pack("4s4s", socket.inet_aton(grupo),
                       socket.inet_aton(interfaz))
    s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)


if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "descubrir":
        for p in descubrir():
            print(f"{p['nombre']}  {p['ip']}:{p['puerto']}")
    elif len(sys.argv) >= 4 and sys.argv[1] == "orden":
        print(orden(sys.argv[2], " ".join(sys.argv[3:])))
    elif len(sys.argv) >= 2 and sys.argv[1] == "quien":
        for r in quien_hay():
            print(r)
    else:
        print(__doc__)
