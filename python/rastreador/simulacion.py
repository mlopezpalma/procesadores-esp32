"""Un día del nodo 78a, simulado despertar a despertar (capítulo 78).

Reproduce lo que hace src/main.cpp: en cada despertar suma al reloj lo que
ha dormido, toma la posición (aquí, de una ruta conocida), aplica la geovalla
del nodo, pregunta al planificador y duerme lo que este diga. Sirve para las
pruebas (ciclo de trabajo, cuota diaria, retraso de las alarmas) y para las
figuras del capítulo.
"""
from __future__ import annotations

import math

from . import planificador as PL
from .geovalla import Circulo, distancia_local

CASA = (41.3870, 2.1700)        # centro de la geovalla del ejemplo (supuesto)


def ruta_ejemplo(t: float) -> tuple[float, float]:
    """Un día: en casa hasta las 8:00, una hora andando hacia el NE a 1,2 m/s
    (unos 4,3 km), aparcado fuera hasta las 17:00, vuelta, y en casa."""
    t = t % 86_400                   # cada día igual
    v, rumbo = 1.2, math.radians(45)
    sale, llega, vuelve, fin = 8 * 3600, 9 * 3600, 17 * 3600, 18 * 3600
    if t < sale or t >= fin:
        d = 0.0
    elif t < llega:
        d = v * (t - sale)
    elif t < vuelve:
        d = v * (llega - sale)
    else:
        d = v * (fin - t)
    dlat = d * math.cos(rumbo) / 6_371_000
    dlon = d * math.sin(rumbo) / (6_371_000 * math.cos(math.radians(CASA[0])))
    return CASA[0] + math.degrees(dlat), CASA[1] + math.degrees(dlon)


def simular(toa_ms: int, segundos: int = 86_400, reglas: PL.Reglas = PL.Reglas(),
            ruta=ruta_ejemplo, radio: float = 300.0, t_fijo: int = 3) -> list[dict]:
    """Lista de despertares: t, posición, si envió, motivo, alarma y sueño."""
    est = PL.Estado()
    valla = Circulo(*CASA, radio)
    lat_env, lon_env = CASA
    pendiente = False
    dormido = 0
    salida = []
    while est.t < segundos:
        est.t += dormido + t_fijo
        lat, lon = ruta(est.t)
        if valla.actualizar(lat, lon):
            pendiente = True
        movido = distancia_local(lat_env, lon_env, lat, lon)
        d = PL.decidir(est, reglas, toa_ms, movido, pendiente)
        if d.enviar:
            lat_env, lon_env = lat, lon
            alarma, pendiente = pendiente, False
        else:
            alarma = False
        salida.append({"t": est.t, "lat": lat, "lon": lon, "envio": d.enviar,
                       "motivo": d.motivo, "alarma": alarma, "fuera": valla.fuera,
                       "dormir": d.dormir})
        dormido = d.dormir
    return salida


def aire_maximo_24h(eventos: list[dict], toa_ms: int) -> float:
    """El mayor tiempo en el aire (s) en cualquier ventana de 24 h."""
    t = [e["t"] for e in eventos if e["envio"]]
    mejor, j = 0, 0
    for i in range(len(t)):
        while t[i] - t[j] >= 86_400:
            j += 1
        mejor = max(mejor, i - j + 1)
    return mejor * toa_ms / 1000
