"""Provisión de secretos en el ESP32 (proyecto 80a) por el puerto serie, sin escribirlos en el código.

El secreto no se pasa nunca como argumento de la orden (quedaría en el historial de la terminal y en la lista de
procesos): se lee con getpass o de una variable de entorno. Viaja en hexadecimal, una línea por secreto:

    PON wifi_clave 6d69636c617665

    python -m seguridad.provision /dev/ttyUSB0 wifi_ssid wifi_clave mqtt_clave
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import sys
import time

CLAVE = re.compile(r"^[a-z0-9_]{1,15}$")   # NVS_KEY_NAME_MAX_SIZE = 16 con el nulo (nvs.h)
VALOR_MAX = 256                             # VALOR_MAX de provision.h


def linea_pon(clave: str, valor: bytes) -> str:
    """La línea que entiende interpretar() de provision.h."""
    if not CLAVE.match(clave):
        raise ValueError("clave: de 1 a 15 caracteres a-z, 0-9 o _")
    if not 1 <= len(valor) <= VALOR_MAX:
        raise ValueError(f"valor: de 1 a {VALOR_MAX} B")
    return f"PON {clave} {valor.hex()}\n"


def leer_secreto(clave: str) -> bytes:
    """De la variable de entorno SECRETO_<CLAVE> o, si no está, preguntando sin eco."""
    v = os.environ.get("SECRETO_" + clave.upper())
    if v is None:
        v = getpass.getpass(f"{clave}: ")
    return v.encode("utf-8")


def provisionar(puerto: str, claves: list[str], baudios: int = 115200) -> int:
    import serial  # pyserial

    with serial.Serial(puerto, baudios, timeout=2) as s:
        time.sleep(2.5)                     # el ESP32 se reinicia al abrir el puerto
        s.reset_input_buffer()
        fallos = 0
        for c in claves:
            s.write(linea_pon(c, leer_secreto(c)).encode())
            r = s.readline().decode(errors="replace").strip()
            print(r)                        # «PON clave: ESP_OK (n B)»: nunca el valor
            fallos += "ESP_OK" not in r
        return fallos


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("puerto")
    a.add_argument("claves", nargs="+")
    args = a.parse_args()
    sys.exit(1 if provisionar(args.puerto, args.claves) else 0)
