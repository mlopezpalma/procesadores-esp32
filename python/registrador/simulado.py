"""Registrador simulado: nodos, radio con pérdidas y pasarela.

Cada nodo usa decision.py con medidas sintéticas (una máquina que se
desequilibra a ratos); la radio pierde una fracción de los ACK; la
pasarela usa pasarela.py. Devuelve, o publica en un broker, lo mismo
que la pasarela 77b real:

    python -m registrador.simulado --host localhost --horas 24
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from . import pasarela as PS
from .decision import EstadoNodo, Medida, confirmar, despertar
from .evento import ANOMALIA, CLASES, LATIDO


def medida(anomala: bool, rng) -> Medida:
    if anomala:
        f = int(rng.integers(2, 5))
        return Medida(4, f, f, float(rng.uniform(2, 4)),
                      float(rng.uniform(0.06, 0.1)), 3900, 1100)
    f = int(rng.random() < 0.05)            # un falso positivo suelto
    return Medida(4, f, 0, float(rng.uniform(0.3, 1.2)),
                  float(rng.uniform(0.02, 0.04)), 3900, 1100)


def simular(n_nodos=3, horas=24.0, periodo_s=60, p_perdida=0.1,
            averias=((2, 300, 420),), semilla=76):
    """averias: (nodo, desde_ciclo, hasta_ciclo) con la máquina mal.
    Devuelve la lista de (tema, carga, retenido) que publicaría la
    pasarela y las estadísticas de la radio."""
    rng = np.random.default_rng(semilla)
    nodos = [EstadoNodo() for _ in range(n_nodos)]
    macs = [bytes([0x24, 0x6F, 0x28, 0, 0, i + 1]) for i in
            range(n_nodos)]
    tabla, salida = PS.Tabla(), []
    radio = {"tramas": 0, "sin_ack": 0}
    for ciclo in range(int(horas * 3600 / periodo_s)):
        ahora = ciclo * periodo_s * 1000
        for k, e in enumerate(nodos):
            mala = any(n == k and a <= ciclo < b for n, a, b in averias)
            if not despertar(e, medida(mala, rng)):
                continue
            radio["tramas"] += 1
            d = e.ev.bytes()
            ack = rng.random() >= p_perdida      # ¿llegó el ACK?
            llego = ack or rng.random() < 0.5    # se perdió la trama
            if llego:                            # o solo su ACK
                r, x = tabla.recibir(macs[k], d, ahora)
                if r == PS.NUEVO:
                    salida.append((PS.tema(x, "evento"),
                                   PS.json_evento(d, -60, x), False))
                    if e.ev.clase != LATIDO:
                        salida.append((PS.tema(x, "estado"),
                                       CLASES[e.ev.clase], True))
            radio["sin_ack"] += not ack
            confirmar(e, ack)
    return salida, radio, tabla


def main() -> None:
    import paho.mqtt.client as mqtt
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--horas", type=float, default=24)
    a = ap.parse_args()
    salida, radio, _ = simular(horas=a.horas)
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "simulado-76")
    c.connect(a.host, a.puerto)
    c.loop_start()
    for tema, carga, ret in salida:
        c.publish(tema, carga, 1, ret).wait_for_publish()
    c.loop_stop()
    print(json.dumps(radio), f"{len(salida)} mensajes")


if __name__ == "__main__":
    main()
