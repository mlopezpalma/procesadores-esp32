"""Prueba de alcance del 51c: lee el CSV de la SD, calcula y dibuja.

Cada línea que escribe el receptor móvil (51c) es
    ms,seq,lat,lon,alt_m,sats,rssi_dbm,snr_db
y la baliza fija está en una posición conocida (--base LAT,LON):
- la distancia de cada punto a la baliza (haversine, capítulo 23);
- los paquetes perdidos, por los huecos del número de secuencia;
- el exponente n que mejor ajusta RSSI = A − 10·n·log₁₀(d);
- un mapa HTML (folium) con cada punto sombreado por su RSSI y una
  gráfica de RSSI frente a distancia.

Uso: python -m lora.alcance ALCANCE.CSV --base 41.3870,2.1700
"""
from __future__ import annotations

import argparse
import csv
import math
from dataclasses import dataclass
from pathlib import Path

from gps.geo import distancia_haversine

CAMPOS = ["ms", "seq", "lat", "lon", "alt_m", "sats", "rssi_dbm",
          "snr_db"]


@dataclass
class Punto:
    ms: int
    seq: int
    lat: float
    lon: float
    alt_m: float
    sats: int
    rssi_dbm: float
    snr_db: float
    d_m: float = math.nan


def leer_csv(ruta) -> list[Punto]:
    """Lee el CSV; descarta la cabecera, las líneas cortadas por un
    apagón y los puntos sin posición."""
    puntos = []
    with open(ruta, encoding="utf-8", newline="") as f:
        for fila in csv.reader(f):
            if len(fila) != len(CAMPOS) or fila[0] == "ms":
                continue
            try:
                p = Punto(int(fila[0]), int(fila[1]), float(fila[2]),
                          float(fila[3]), float(fila[4]), int(fila[5]),
                          float(fila[6]), float(fila[7]))
            except ValueError:
                continue
            if p.sats > 0 and (p.lat, p.lon) != (0, 0):
                puntos.append(p)
    return puntos


def con_distancias(puntos, base) -> list[Punto]:
    for p in puntos:
        p.d_m = distancia_haversine(base[0], base[1], p.lat, p.lon)
    return puntos


def perdidos(puntos) -> tuple[int, int]:
    """(recibidos, perdidos) por los huecos de la secuencia."""
    huecos = 0
    for a, b in zip(puntos, puntos[1:]):
        salto = (b.seq - a.seq) % 65536
        huecos += max(salto - 1, 0)
    return len(puntos), huecos


def ajustar_exponente(puntos, d_min_m=10.0) -> tuple[float, float]:
    """Mínimos cuadrados de RSSI frente a x = log₁₀(d): la pendiente
    es −10·n. Devuelve (A, n), con A el RSSI extrapolado a 1 m."""
    xy = [(math.log10(p.d_m), p.rssi_dbm) for p in puntos
          if p.d_m >= d_min_m]
    if len(xy) < 2:
        raise ValueError("hacen falta dos puntos a más de d_min_m")
    mx = sum(x for x, _ in xy) / len(xy)
    my = sum(y for _, y in xy) / len(xy)
    sxx = sum((x - mx) ** 2 for x, _ in xy)
    if sxx == 0:
        raise ValueError("todos los puntos están a la misma distancia")
    m = sum((x - mx) * (y - my) for x, y in xy) / sxx
    return my - m * mx, -m / 10


def mapa(puntos, base, salida) -> None:
    """Mapa HTML de OpenStreetMap: más oscuro cuanto mejor llega."""
    import folium

    m = folium.Map(location=base, zoom_start=14)
    folium.Marker(base, tooltip="baliza fija").add_to(m)
    for p in puntos:
        g = int(max(0, min(200, 200 - 4 * (p.rssi_dbm + 130))))
        color = f"#{g:02x}{g:02x}{g:02x}"   # −130 dBm claro, −80 negro
        texto = f"{p.d_m:.0f} m · {p.rssi_dbm:.0f} dBm · {p.snr_db} dB"
        folium.CircleMarker((p.lat, p.lon), radius=5, color=color,
                            fill=True, fill_opacity=0.9,
                            tooltip=texto).add_to(m)
    m.save(str(salida))


def grafica(puntos, salida, f_hz=869.525e6, pire_dbm=17.0) -> None:
    """RSSI medido frente a distancia, con Friis y con el ajuste."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from .aire import perdidas_espacio_libre_db

    a, n = ajustar_exponente(puntos)
    ds = sorted(p.d_m for p in puntos if p.d_m > 0)
    libre = [pire_dbm - perdidas_espacio_libre_db(d, f_hz) for d in ds]
    fig, ax = plt.subplots(figsize=(4.7, 3.0), dpi=300)
    ax.scatter([p.d_m for p in puntos], [p.rssi_dbm for p in puntos],
               s=6, c="0.3", label="medidas")
    ax.plot(ds, libre, "k--", lw=1, label="espacio libre")
    ax.plot(ds, [a - 10 * n * math.log10(d) for d in ds], "k-", lw=1,
            label=f"ajuste n = {n:.2f}")
    ax.set_xscale("log")
    ax.set_xlabel("distancia a la baliza (m)", fontsize=8)
    ax.set_ylabel("RSSI (dBm)", fontsize=8)
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(salida)
    plt.close(fig)


def principal() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--base", required=True, help="LAT,LON")
    ap.add_argument("--mapa", default="alcance.html")
    ap.add_argument("--png", default="alcance.png")
    a = ap.parse_args()
    base = tuple(float(x) for x in a.base.split(","))
    pts = con_distancias(leer_csv(a.csv), base)
    rec, per = perdidos(pts)
    print(f"{rec} recibidos, {per} perdidos "
          f"({100 * per / max(1, rec + per):.1f} %)")
    print(f"distancia máxima: {max(p.d_m for p in pts):.0f} m")
    a0, n = ajustar_exponente(pts)
    print(f"ajuste: RSSI = {a0:.1f} dBm − 10·{n:.2f}·log10(d)")
    mapa(pts, base, a.mapa)
    grafica(pts, a.png)


if __name__ == "__main__":
    principal()
