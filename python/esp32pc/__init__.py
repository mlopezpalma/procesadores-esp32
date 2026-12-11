"""esp32pc: hablar con el ESP32 desde Python (capítulo 57).

Una sola forma de trabajar para todos los caminos:

    from esp32pc import Orden, conectar
    with conectar("serie:auto") as placa:      # o mqtt://, udp://
        print(placa.siguiente())                   # una Medida
        print(placa.enviar(Orden("led", 1)))       # una Respuesta

Módulos:
  mensajes    Medida, Orden y Respuesta (lo común)
  tramas      tramas con CRC-16 de 10b y 57a
  transporte  la clase base y conectar(url)
  serie, mqtt, udp, http, ws, coap, ble   un transporte cada uno
  registro    CSV;  grafica  búfer y gráfica en vivo (matplotlib)
  simulado    el ESP32 simulado de las pruebas
Línea de órdenes: python -m esp32pc --help
"""
from .mensajes import Medida, Orden, Respuesta
from .transporte import Transporte, conectar

__all__ = ["Medida", "Orden", "Respuesta", "Transporte", "conectar"]
