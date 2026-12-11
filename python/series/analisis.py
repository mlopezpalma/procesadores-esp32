"""Análisis de series con pandas: medias, anomalías y comparación.

Funciones sobre un DataFrame indexado por tiempo (UTC), con una
columna «placa» y una columna por magnitud, como el que devuelve
series.leer.
"""
from __future__ import annotations

import pandas as pd


def medias(df: pd.DataFrame, columna: str, periodo="1h"):
    """Media, mínimo, máximo y número de muestras por placa y
    periodo. Un periodo sin muestras sale con n = 0: es un hueco."""
    return (df.groupby("placa")[columna].resample(periodo)
            .agg(["mean", "min", "max", "count"])
            .rename(columns={"mean": "media", "count": "n"}))


def anomalias(serie: pd.Series, ventana=30, umbral=5.0) -> pd.Series:
    """Muestras que se alejan de la mediana móvil más de «umbral»
    veces la desviación absoluta mediana (MAD) de la ventana.

    Se usa la mediana y no la media porque un pico no la arrastra:
    con la media y la desviación típica, el propio pico infla la
    desviación y se esconde. 1,4826 · MAD estima la desviación
    típica si el ruido es normal."""
    med = serie.rolling(ventana, center=True, min_periods=5).median()
    mad = (serie - med).abs().rolling(ventana, center=True,
                                      min_periods=5).median()
    escala = 1.4826 * mad.clip(lower=1e-9)
    return ((serie - med).abs() / escala) > umbral


def comparar(df: pd.DataFrame, columna: str, a: str, b: str,
             periodo="10min") -> dict:
    """Dos placas que miden lo mismo: diferencia media, su dispersión
    y correlación, con las dos series llevadas a la misma rejilla."""
    s = (df[df.placa.isin([a, b])].groupby("placa")[columna]
         .resample(periodo).mean().unstack(0).dropna())
    dif = s[a] - s[b]
    return {"n": len(s), "dif_media": float(dif.mean()),
            "dif_desv": float(dif.std()),
            "correlacion": float(s[a].corr(s[b]))}


def huecos(df: pd.DataFrame, periodo_s: float, factor=3.0):
    """Intervalos sin datos de cada placa más largos que factor ×
    el periodo de muestreo: red caída, placa colgada…"""
    filas = []
    for placa, g in df.groupby("placa"):
        t = g.index.to_series()
        d = t.diff().dt.total_seconds()
        for fin, seg in d[d > factor * periodo_s].items():
            filas.append({"placa": placa, "desde": fin -
                          pd.Timedelta(seconds=seg), "hasta": fin,
                          "segundos": seg})
    return pd.DataFrame(filas)
