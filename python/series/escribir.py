"""Escribir en InfluxDB 2 por HTTP, por lotes, sin bibliotecas.

Es lo mismo que hace el proyecto 61a en el ESP32, en Python:
  - junta las líneas en lotes (InfluxDB recomienda 5000 líneas);
  - comprime con gzip;
  - 204 → hecho; 429 o 503 → espera lo que diga Retry-After y
    reintenta; 400 → el lote tiene una línea mala y no se reintenta;
    401 o 404 → error de configuración: se avisa y se para.

    python -m series.escribir --url http://localhost:8086 \\
        --org casa --bucket libro --token $INFLUX_TOKEN medidas.lp
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import time
import urllib.error
import urllib.request
from urllib.parse import urlencode


class ErrorInflux(RuntimeError):
    def __init__(self, codigo: int, mensaje: str):
        super().__init__(f"{codigo}: {mensaje}")
        self.codigo = codigo


class Escritor:
    def __init__(self, url, org, bucket, token, precision="s",
                 lote=5000, comprimir=True, reintentos=5,
                 dormir=time.sleep):
        q = urlencode({"org": org, "bucket": bucket,
                       "precision": precision})
        self.destino = f"{url.rstrip('/')}/api/v2/write?{q}"
        self.token, self.lote = token, lote
        self.comprimir, self.reintentos = comprimir, reintentos
        self.dormir = dormir                 # inyectable en pruebas
        self.enviadas = 0

    def _enviar(self, lineas: list[str]) -> None:
        cuerpo = ("\n".join(lineas) + "\n").encode()
        cab = {"Authorization": f"Token {self.token}",
               "Content-Type": "text/plain; charset=utf-8"}
        if self.comprimir:
            cuerpo = gzip.compress(cuerpo)
            cab["Content-Encoding"] = "gzip"
        for intento in range(self.reintentos + 1):
            pet = urllib.request.Request(self.destino, data=cuerpo,
                                         headers=cab, method="POST")
            try:
                with urllib.request.urlopen(pet, timeout=10):
                    self.enviadas += len(lineas)
                    return                         # 204
            except urllib.error.HTTPError as e:
                texto = e.read().decode(errors="replace")
                if e.code in (429, 503) and intento < self.reintentos:
                    espera = float(e.headers.get("Retry-After", 2 **
                                                 intento))
                    self.dormir(espera)
                    continue
                try:
                    texto = json.loads(texto).get("message", texto)
                except ValueError:
                    pass
                raise ErrorInflux(e.code, texto) from None
        raise ErrorInflux(503, "sin respuesta tras los reintentos")

    def escribir(self, lineas) -> int:
        """Envía todas las líneas en lotes; devuelve cuántas."""
        lote = []
        for ln in lineas:
            lote.append(ln)
            if len(lote) == self.lote:
                self._enviar(lote)
                lote = []
        if lote:
            self._enviar(lote)
        return self.enviadas


def escribir_con_cliente_oficial(url, org, bucket, token, lineas,
                                 precision="s"):
    """Lo mismo con influxdb-client (el cliente oficial de la 2.x)."""
    from influxdb_client import InfluxDBClient, WritePrecision
    from influxdb_client.client.write_api import SYNCHRONOUS
    prec = {"s": WritePrecision.S, "ms": WritePrecision.MS,
            "us": WritePrecision.US, "ns": WritePrecision.NS}[precision]
    with InfluxDBClient(url=url, token=token, org=org) as cliente:
        api = cliente.write_api(write_options=SYNCHRONOUS)
        api.write(bucket=bucket, record=list(lineas),
                  write_precision=prec)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8086")
    ap.add_argument("--org", required=True)
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--token", default=os.environ.get("INFLUX_TOKEN"))
    ap.add_argument("--precision", default="s")
    ap.add_argument("archivo")
    a = ap.parse_args()
    with open(a.archivo, encoding="utf-8") as f:
        lineas = [ln.rstrip("\n") for ln in f if ln.strip()]
    n = Escritor(a.url, a.org, a.bucket, a.token,
                 a.precision).escribir(lineas)
    print(f"{n} líneas escritas")


if __name__ == "__main__":
    main()
