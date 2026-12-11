"""Puesta en marcha de la instalación: unir, nombrar y enlazar.

    python -m domotica.instalar --host 192.168.1.10

1. Abre la red (permit_join) el tiempo pedido.
2. Mira bridge/devices: cada aparato cuyo model_id está en
   casa.MODELOS y aún no tiene su nombre se renombra
   (bridge/request/device/rename).
3. Crea los enlaces de casa.ENLACES (bridge/request/device/bind).
   Un aparato con pila tiene que estar despierto para aceptarlo: el
   interruptor 74c se queda 3 min despierto al encenderlo.
Fuentes: «MQTT Topics and Messages» y «Binding», documentación de
Zigbee2MQTT 2.x.
"""
from __future__ import annotations

import time

from zigbee.z2m import ErrorZ2M, Zigbee2MQTT

from . import casa


def pendientes_de_nombre(dispositivos: list[dict]) -> list[tuple]:
    """(ieee, nombre actual, nombre que le toca) de los aparatos
    del libro que aún no lo tienen."""
    res = []
    for d in dispositivos:
        quiere = casa.MODELOS.get(d.get("model_id", ""))
        if quiere and d.get("friendly_name") != quiere:
            res.append((d["ieee_address"], d["friendly_name"], quiere))
    return res


def completa(dispositivos: list[dict]) -> bool:
    """¿Están ya todos los aparatos de la casa con su nombre?"""
    nombres = {d.get("friendly_name") for d in dispositivos}
    return set(casa.MODELOS.values()) <= nombres


def nombrar(z: Zigbee2MQTT) -> list[str]:
    hechos = []
    for ieee, _, nuevo in pendientes_de_nombre(z.dispositivos()):
        z.peticion("device/rename", {"from": ieee, "to": nuevo})
        hechos.append(nuevo)
    return hechos


def enlazar(z: Zigbee2MQTT, intentos: int = 3) -> list[dict]:
    """Crea cada enlace; reintenta si el origen estaba dormido."""
    hechos = []
    for origen, destino, clusters in casa.ENLACES:
        for i in range(intentos):
            try:
                hechos.append(z.peticion("device/bind", {
                    "from": origen, "to": destino,
                    "clusters": clusters}, segundos=10))
                break
            except ErrorZ2M:
                if i == intentos - 1:
                    raise
                time.sleep(2)
    return hechos


def main(argv: list[str] | None = None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--abrir", type=int, default=180,
                    help="segundos con la red abierta")
    a = ap.parse_args(argv)
    z = Zigbee2MQTT(a.host, a.puerto, casa.BASE)
    try:
        z.permitir_union(a.abrir)
        print(f"Red abierta {a.abrir} s: enciende los aparatos")
        fin = time.monotonic() + a.abrir
        while time.monotonic() < fin and \
                not completa(z.dispositivos()):
            print("renombrados:", nombrar(z))
            time.sleep(5)
        z.permitir_union(0)
        for e in enlazar(z):
            print("enlace:", e)
    finally:
        z.cerrar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
