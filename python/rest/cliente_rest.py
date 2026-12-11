"""Cliente REST del ESP32 (capítulo 41) con requests.

Lee el estado, enciende o apaga el LED y consulta las medidas, con
plazo de espera y reintentos (la WiFi pierde paquetes y la placa
puede estar reiniciando). Uso:
    python cliente_rest.py http://placa.local estado
    python cliente_rest.py http://192.168.1.50 led 1
"""
from __future__ import annotations

import sys

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class ClienteEsp32:
    def __init__(self, base: str, plazo: float = 3.0,
                 reintentos: int = 3):
        self.base = base.rstrip("/")
        self.plazo = plazo
        self.sesion = requests.Session()     # reutiliza la conexión TCP
        politica = Retry(total=reintentos, backoff_factor=0.3,
                         status_forcelist=(502, 503, 504),
                         allowed_methods=("GET", "POST"))
        self.sesion.mount("http://", HTTPAdapter(max_retries=politica))

    def _json(self, r: requests.Response):
        r.raise_for_status()                 # 4xx o 5xx -> excepción
        return r.json()

    def estado(self) -> dict:
        return self._json(self.sesion.get(f"{self.base}/api/estado",
                                          timeout=self.plazo))

    def led(self, encendido: bool) -> bool:
        r = self.sesion.post(f"{self.base}/api/led",
                             json={"encendido": encendido},
                             timeout=self.plazo)
        return self._json(r)["led"]

    def medidas(self) -> list:
        return self._json(self.sesion.get(f"{self.base}/api/medidas",
                                          timeout=self.plazo))


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    c = ClienteEsp32(sys.argv[1])
    if sys.argv[2] == "estado":
        print(c.estado())
    elif sys.argv[2] == "led":
        print("LED:", c.led(sys.argv[3] == "1"))
    elif sys.argv[2] == "medidas":
        for m in c.medidas():
            print(m)
