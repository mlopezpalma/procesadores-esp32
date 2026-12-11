"""Cliente de PC para un nodo Meshtastic con el paquete oficial.

Se conecta por USB (serie), por la red (TCP, puerto 4403) o por BLE,
escribe cada mensaje que llega y envía lo que teclees. Funciona igual
en Linux, Windows y macOS; solo cambia el nombre del puerto serie
(/dev/ttyUSB0, /dev/ttyACM0, COM5, /dev/cu.usbserial-…).

Instalación:  python -m pip install meshtastic==2.7.11
Uso:          python -m malla.cliente --serie /dev/ttyUSB0
              python -m malla.cliente --tcp 192.168.1.50
              python -m malla.cliente --ble Meshtastic_1a2b
"""
from __future__ import annotations

import argparse
import sys


def describir(paquete: dict) -> str:
    """Una línea a partir del dict que entrega «meshtastic.receive»."""
    d = paquete.get("decoded", {})
    puerto = d.get("portnum", "?")
    de = paquete.get("fromId") or f"!{paquete.get('from', 0):08x}"
    extra = ""
    if "hopStart" in paquete and "hopLimit" in paquete:
        saltos = paquete["hopStart"] - paquete["hopLimit"]
        extra += f" · {saltos} saltos"
    if "rxSnr" in paquete:
        extra += (f" · SNR {paquete['rxSnr']:.1f} dB, "
                  f"RSSI {paquete.get('rxRssi', '?')} dBm")
    if puerto == "TEXT_MESSAGE_APP":
        cuerpo = f"«{d.get('text', '')}»"
    elif puerto == "POSITION_APP":
        p = d.get("position", {})
        cuerpo = f"posición {p.get('latitude')}, {p.get('longitude')}"
    elif puerto == "TELEMETRY_APP":
        t = d.get("telemetry", {})
        medidas = t.get("environmentMetrics") or t.get("deviceMetrics")
        cuerpo = f"telemetría {medidas}"
    else:
        cuerpo = puerto
    return f"{de}: {cuerpo}{extra}"


def conectar(a):   # pragma: no cover - necesita un nodo real
    if a.tcp:
        from meshtastic.tcp_interface import TCPInterface
        return TCPInterface(hostname=a.tcp)
    if a.ble:
        from meshtastic.ble_interface import BLEInterface
        return BLEInterface(address=a.ble)
    from meshtastic.serial_interface import SerialInterface
    return SerialInterface(devPath=a.serie)    # None: lo busca


def principal() -> None:   # pragma: no cover - necesita un nodo real
    ap = argparse.ArgumentParser(description=__doc__)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--serie", help="puerto serie (sin él, lo busca)")
    g.add_argument("--tcp", help="IP o nombre del nodo con WiFi")
    g.add_argument("--ble", help="nombre o dirección BLE del nodo")
    a = ap.parse_args()
    try:
        from pubsub import pub
    except ImportError:
        sys.exit("Falta: python -m pip install meshtastic==2.7.11")
    nodo = conectar(a)
    pub.subscribe(lambda packet, interface: print(describir(packet)),
                  "meshtastic.receive")
    yo = (nodo.getMyNodeInfo() or {}).get("user", {})
    print("Conectado a", yo.get("longName", "?"),
          "— escribe y pulsa Intro; Ctrl+D sale")
    try:
        for linea in sys.stdin:
            if linea.strip():
                nodo.sendText(linea.strip())   # difusión, canal 0
    finally:
        nodo.close()


if __name__ == "__main__":
    principal()
