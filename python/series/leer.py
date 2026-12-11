"""Leer de InfluxDB 2 con Flux y dejarlo en un DataFrame de pandas.

Dos formas: con el cliente oficial (query_data_frame) o con una
petición HTTP y el CSV plano (dialect sin anotaciones). La consulta
pone los campos en columnas con pivot(), que es lo cómodo en pandas.

    python -m series.leer --org casa --bucket libro \\
        --medida ambiente --horas 24 --csv ambiente.csv
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import urllib.request

import pandas as pd


def flux(bucket: str, medida: str, horas: float) -> str:
    return (f'from(bucket: "{bucket}")\n'
            f"  |> range(start: -{horas}h)\n"
            f'  |> filter(fn: (r) => r._measurement == "{medida}")\n'
            '  |> pivot(rowKey: ["_time"], columnKey: ["_field"],\n'
            '           valueColumn: "_value")\n')


def _limpiar(df: pd.DataFrame) -> pd.DataFrame:
    quitar = [c for c in ("result", "table", "_start", "_stop",
                          "_measurement", "Unnamed: 0") if c in df]
    df = df.drop(columns=quitar)
    df["_time"] = pd.to_datetime(df["_time"], utc=True)
    return (df.rename(columns={"_time": "tiempo"})
            .set_index("tiempo").sort_index())


def leer_http(url, org, token, consulta) -> pd.DataFrame:
    """POST /api/v2/query con «annotations: []»: CSV plano."""
    cuerpo = json.dumps({"query": consulta, "type": "flux",
                         "dialect": {"annotations": [],
                                     "header": True}}).encode()
    pet = urllib.request.Request(
        f"{url.rstrip('/')}/api/v2/query?org={org}", data=cuerpo,
        method="POST", headers={"Authorization": f"Token {token}",
                                "Content-Type": "application/json",
                                "Accept": "application/csv"})
    with urllib.request.urlopen(pet, timeout=30) as r:
        texto = r.read().decode()
    # Flux devuelve una tabla por combinación de etiquetas, separadas
    # por una línea en blanco y cada una con su cabecera: si una placa
    # lleva una etiqueta más, sus columnas no son las de las demás.
    tablas = [t for t in re.split(r"\r?\n\r?\n", texto) if t.strip()]
    if not tablas:
        return pd.DataFrame()
    return _limpiar(pd.concat([pd.read_csv(io.StringIO(t))
                               for t in tablas], ignore_index=True))


def leer_con_cliente_oficial(url, org, token, consulta):
    from influxdb_client import InfluxDBClient
    with InfluxDBClient(url=url, token=token, org=org) as cliente:
        df = cliente.query_api().query_data_frame(consulta)
    if isinstance(df, list):                 # varias tablas
        df = pd.concat(df)
    return _limpiar(df)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:8086")
    ap.add_argument("--org", required=True)
    ap.add_argument("--bucket", required=True)
    ap.add_argument("--token", default=os.environ.get("INFLUX_TOKEN"))
    ap.add_argument("--medida", default="ambiente")
    ap.add_argument("--horas", type=float, default=24)
    ap.add_argument("--csv")
    a = ap.parse_args()
    df = leer_http(a.url, a.org, a.token,
                   flux(a.bucket, a.medida, a.horas))
    print(df.describe())
    if a.csv:
        df.to_csv(a.csv)


if __name__ == "__main__":
    main()
