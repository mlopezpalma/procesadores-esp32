"""Capítulo 73, ejercicio 13 — Vigilar una estación desde sus cargas.

vigilar() recibe las cargas de una estación en orden de llegada, como
pares (hora en s, dict de la carga de libro/<placa>/meteo), y
devuelve los avisos: reinicio (n baja), hueco (más de tres periodos
sin dato) y WiFi que empeora (media de «ms» de la última hora un 50 %
mayor que la del último día).
"""
from __future__ import annotations

from statistics import mean

HORA, DIA = 3600, 86400


def vigilar(cargas: list[tuple[float, dict]], periodo_s: float = 300
            ) -> list[tuple[float, str]]:
    avisos = []
    previa = None
    for t, c in cargas:
        if previa is not None:
            tp, cp = previa
            if "n" in c and "n" in cp and c["n"] < cp["n"]:
                avisos.append((t, "reinicio"))
            if t - tp > 3 * periodo_s:
                avisos.append((t, "hueco"))
        previa = (t, c)
    if cargas:
        ahora = cargas[-1][0]
        hora = [c["ms"] for t, c in cargas if ahora - t <= HORA
                and "ms" in c]
        dia = [c["ms"] for t, c in cargas if ahora - t <= DIA
               and "ms" in c]
        if hora and dia and mean(hora) > 1.5 * mean(dia):
            avisos.append((ahora, "wifi"))
    return avisos
