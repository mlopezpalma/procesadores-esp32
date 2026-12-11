"""Paquete mqtt del libro (capítulos 42 y 43).

- paquetes: codifica y decodifica paquetes MQTT 3.1.1 y 5 byte a byte.
- espia: proxy TCP que captura el tráfico entre un cliente y el broker.
- broker_local: arranca un Mosquitto en un puerto libre para pruebas.
- dispositivo: «ESP32 simulado» con sensor, relé, retain y last will.
- orden: pedir una orden y esperar la respuesta (MQTT 5).
- banco: latencia y caudal según el QoS contra un Mosquitto local.
- ha: carga de descubrimiento de Home Assistant.
- cola: cola persistente con reenvío ordenado (gemela de la del 43b).
"""
from .paquetes import (ErrorPaquete, codificar_longitud, decodificar,
                       decodificar_longitud, trocear)

__all__ = ["ErrorPaquete", "codificar_longitud", "decodificar",
           "decodificar_longitud", "trocear"]
