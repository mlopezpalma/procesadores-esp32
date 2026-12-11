"""Línea de órdenes de esp32pc (desde repo/python):

  python -m esp32pc escuchar serie:auto --segundos 30 --csv datos.csv
  python -m esp32pc escuchar mqtt://192.168.1.10/a1b2c3 --grafica
  python -m esp32pc orden http://192.168.1.50 "led 1"
  python -m esp32pc dibujar datos.csv datos.png
  python -m esp32pc simular serie|mqtt|udp|http|ws|coap [--puerto N]
"""
from __future__ import annotations

import argparse
import sys
import time

from . import conectar
from .mensajes import Orden


def escuchar(a) -> int:
    from .registro import RegistroCsv
    registro = RegistroCsv(a.csv) if a.csv else None
    with conectar(a.url) as t:
        if registro:
            t.al_medir(registro.anotar)
        if a.grafica:              # la ventana, en el hilo principal
            import matplotlib.pyplot as plt

            from .grafica import GraficaViva, SerieTemporal
            serie = SerieTemporal()
            t.al_medir(serie.anadir)
            g = GraficaViva(serie, a.url)  # noqa: F841 - mantiene viva
            plt.show()
        else:
            for m in t.medidas(a.segundos):
                temp = "—" if m.temp is None else f"{m.temp:6.2f} °C"
                print(f"{m.origen:5} {m.id:8} t={m.t_ms:>9} ms "
                      f"{temp} led={int(m.led)}")
    if registro:
        registro.cerrar()
        print(f"{registro.filas} filas en {a.csv}")
    return 0


def orden(a) -> int:
    try:
        o = Orden.de_texto(a.orden)     # antes de abrir nada
    except ValueError as e:
        print(f"orden rechazada: {e}")
        return 2
    with conectar(a.url) as t:
        r = t.enviar(o)
    print(r.texto)
    return 0 if r.ok else 1


def simular(a) -> int:
    from . import simulado
    if a.camino == "serie":
        s = simulado.SerieSimulada()
        print(f"placa simulada en {s.nombre}")
    elif a.camino == "mqtt":
        s = simulado.MqttSimulada(a.host, a.puerto or 1883)
        print(f"placa {s.placa.id} en mqtt://{a.host}")
    elif a.camino == "udp":
        s = simulado.UdpSimulada(a.puerto or 4210, a.host)
        print(f"datagramas a {a.host}:{s.destino[1]}")
    elif a.camino == "http":
        s = simulado.HttpSimulada(a.puerto or 8080)
        print(f"API en http://127.0.0.1:{s.puerto}")
    elif a.camino == "ws":
        s = simulado.WsSimulada(a.puerto or 8081)
        print(f"WebSocket en ws://127.0.0.1:{s.puerto}/ws")
    else:
        s = simulado.CoapSimulada(a.puerto or 5683)
        print(f"CoAP en coap://127.0.0.1:{s.puerto}")
    with s:
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pass
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="esp32pc", description=__doc__,
                                 formatter_class=argparse
                                 .RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="orden_cli", required=True)
    e = sub.add_parser("escuchar")
    e.add_argument("url")
    e.add_argument("--segundos", type=float)
    e.add_argument("--csv")
    e.add_argument("--grafica", action="store_true")
    o = sub.add_parser("orden")
    o.add_argument("url")
    o.add_argument("orden")
    d = sub.add_parser("dibujar")
    d.add_argument("csv")
    d.add_argument("png")
    s = sub.add_parser("simular")
    s.add_argument("camino", choices=["serie", "mqtt", "udp", "http",
                                      "ws", "coap"])
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--puerto", type=int)
    a = ap.parse_args(argv)
    if a.orden_cli == "escuchar":
        return escuchar(a)
    if a.orden_cli == "orden":
        return orden(a)
    if a.orden_cli == "dibujar":
        from .grafica import dibujar_csv
        print(f"{dibujar_csv(a.csv, a.png)} medidas en {a.png}")
        return 0
    return simular(a)


if __name__ == "__main__":
    sys.exit(main())
