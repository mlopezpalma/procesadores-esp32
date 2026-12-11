"""Ejercicio 61.9: ¿se separan dos placas con el tiempo?

Lleva las dos series a la misma rejilla (como analisis.comparar), y
ajusta una recta a su diferencia con mínimos cuadrados. La pendiente,
en °C por día, es la deriva relativa; el error típico de la pendiente
dice si es distinguible de cero.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def deriva(df: pd.DataFrame, columna: str, a: str, b: str,
           periodo="10min") -> dict:
    s = (df[df.placa.isin([a, b])].groupby("placa")[columna]
         .resample(periodo).mean().unstack(0).dropna())
    dif = (s[a] - s[b]).to_numpy()
    dias = (s.index - s.index[0]).total_seconds().to_numpy() / 86400
    if len(dif) < 3 or np.ptp(dias) == 0:
        raise ValueError("hacen falta al menos 3 puntos en el tiempo")
    pendiente, origen = np.polyfit(dias, dif, 1)
    resto = dif - (pendiente * dias + origen)
    error = np.sqrt(resto.var(ddof=2) /
                    ((dias - dias.mean()) ** 2).sum())
    return {"pendiente_dia": float(pendiente),
            "error_dia": float(error),
            "significativa": bool(abs(pendiente) > 3 * error)}
