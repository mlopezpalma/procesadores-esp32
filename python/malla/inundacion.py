"""Simulación de la inundación controlada de Meshtastic.

Reglas del firmware 2.7.26 que se modelan:
1. Quien origina un paquete lo emite con hop_limit = saltos (3).
2. Quien lo oye por primera vez lo entrega y, si hop_limit > 0,
   programa una retransmisión con hop_limit − 1. Si ya lo había oído
   (mismo origen e id), lo descarta.
3. La espera antes de retransmitir crece con la SNR con que se oyó
   (getTxDelayMsecWeighted): quien oyó peor, que suele estar más lejos,
   retransmite antes. Los ROUTER esperan menos que los CLIENT.
4. Un CLIENT que oye a otro retransmitir el mismo paquete mientras
   espera cancela la suya (perhapsCancelDupe). Un ROUTER nunca cancela.
Simplificaciones: no hay colisiones y cada nodo oye a los que están
dentro de su alcance, con una SNR que baja con la distancia.
"""
from __future__ import annotations

import heapq
import math
from dataclasses import dataclass, field

CW_MIN, CW_MAX = 3, 8            # RadioInterface.h
SNR_MIN, SNR_MAX = -20.0, 10.0   # RadioInterface::getCWsize


@dataclass
class Nodo:
    nombre: str
    x: float
    y: float
    rol: str = "CLIENT"          # CLIENT, CLIENT_MUTE o ROUTER


@dataclass
class Resultado:
    salto: dict = field(default_factory=dict)     # nodo → salto
    padre: dict = field(default_factory=dict)     # de quién lo oyó
    emisiones: list = field(default_factory=list)  # (t, nodo, hl)
    canceladas: list = field(default_factory=list)

    @property
    def transmisiones(self) -> int:
        return len(self.emisiones)


def ventana(snr: float) -> int:
    """CWsize: de 3 con SNR −20 dB a 8 con +10 dB (lineal, entero)."""
    s = min(max(snr, SNR_MIN), SNR_MAX)
    return int(CW_MIN + (s - SNR_MIN) * (CW_MAX - CW_MIN)
               / (SNR_MAX - SNR_MIN))


def espera(snr: float, rol: str, ranura: float, azar=0.5) -> float:
    """Espera antes de retransmitir; azar ∈ [0, 1) hace de random()."""
    cw = ventana(snr)
    if rol == "ROUTER":
        return math.floor(azar * 2 * cw) * ranura
    return 2 * CW_MAX * ranura + math.floor(azar * 2 ** cw) * ranura


def snr_por_distancia(d: float, alcance: float) -> float:
    """+10 dB al lado del emisor y −20 dB en el borde del alcance."""
    return SNR_MAX - (SNR_MAX - SNR_MIN) * min(d / alcance, 1.0)


def simular(nodos, origen, alcance, saltos=3, toa=1.0, ranura=0.1,
            azar=0.5) -> Resultado:
    """Propaga un paquete de difusión desde origen (tiempos en s)."""
    por_nombre = {n.nombre: n for n in nodos}
    res = Resultado(salto={origen: 0})
    pendientes = {}                     # nodo → instante de su emisión
    cola = [(0.0, 0, origen, saltos)]   # (t, orden, nodo, hop_limit)
    orden = 0
    while cola:
        t, _, nombre, hl = heapq.heappop(cola)
        if nombre != origen and pendientes.get(nombre) != t:
            continue                     # retransmisión cancelada
        pendientes.pop(nombre, None)
        res.emisiones.append((t, nombre, hl))
        a = por_nombre[nombre]
        for b in nodos:
            d = math.hypot(a.x - b.x, a.y - b.y)
            if b is a or d > alcance:
                continue
            if b.nombre in res.salto:    # duplicado
                if b.nombre in pendientes and b.rol != "ROUTER":
                    del pendientes[b.nombre]
                    res.canceladas.append(b.nombre)
                continue
            res.salto[b.nombre] = saltos - hl + 1
            res.padre[b.nombre] = nombre
            if hl > 0 and b.rol != "CLIENT_MUTE":
                snr = snr_por_distancia(d, alcance)
                cuando = t + toa + espera(snr, b.rol, ranura, azar)
                pendientes[b.nombre] = cuando
                orden += 1
                heapq.heappush(cola, (cuando, orden, b.nombre, hl - 1))
    return res
