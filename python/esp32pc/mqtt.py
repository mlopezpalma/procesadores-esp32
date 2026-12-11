"""Transporte MQTT (paho-mqtt 2.2.0) con los temas de 57b.

    esp32pc/<id>/medida     JSON          placa -> PC, QoS 0
    esp32pc/<id>/orden      «led 1»       PC -> placa, QoS 1
    esp32pc/<id>/respuesta  «ok led 1»    placa -> PC
    esp32pc/<id>/estado     online/offline (retain y last will)

Con id «+» escucha todas las placas (comodín de un nivel, cap. 42);
para enviar una orden hace falta un id concreto. paho tiene su
propio hilo (loop_start): las funciones de aviso corren en él.
"""
from __future__ import annotations

import queue
import uuid

import paho.mqtt.client as mqtt

from .mensajes import Medida, Orden, Respuesta
from .transporte import Transporte

RAIZ = "esp32pc"


class TransporteMqtt(Transporte):
    nombre = "mqtt"

    def __init__(self, host: str = "127.0.0.1", puerto: int = 1883,
                 placa: str = "+", usuario: str | None = None,
                 clave: str | None = None):
        super().__init__()
        self.host, self.puerto, self.placa = host, puerto, placa
        self.estados: dict[str, str] = {}      # id -> online/offline
        self._respuestas: queue.Queue = queue.Queue()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             client_id=f"pc-{uuid.uuid4().hex[:8]}")
        if usuario:
            self.c.username_pw_set(usuario, clave)
        self.c.on_connect = self._conectado
        self.c.on_message = self._mensaje

    def _conectado(self, cli, datos, banderas, codigo, props) -> None:
        # al reconectar también: la sesión es limpia
        base = f"{RAIZ}/{self.placa}"
        cli.subscribe([(f"{base}/medida", 0), (f"{base}/estado", 1),
                       (f"{base}/respuesta", 1)])

    def _mensaje(self, cli, datos, msg) -> None:
        partes = msg.topic.split("/")
        if len(partes) != 3:
            return
        placa, tipo = partes[1], partes[2]
        if tipo == "medida":
            try:
                m = Medida.de_json(msg.payload)
            except ValueError:
                return                 # carga rota: se ignora
            m.id = m.id or placa
            self._entregar(m)
        elif tipo == "estado":
            self.estados[placa] = msg.payload.decode(errors="replace")
        elif tipo == "respuesta":
            self._respuestas.put(msg.payload.decode(errors="replace"))

    def abrir(self) -> "TransporteMqtt":
        self.c.connect(self.host, self.puerto, keepalive=30)
        self.c.loop_start()
        return self

    def enviar(self, orden: Orden, plazo: float = 3.0) -> Respuesta:
        if self.placa == "+":
            raise ValueError("para enviar, indica la placa en la URL")
        while not self._respuestas.empty():   # restos de antes
            self._respuestas.get_nowait()
        tema = f"{RAIZ}/{self.placa}/orden"
        self.c.publish(tema, orden.texto(), qos=1).wait_for_publish(
            plazo)
        try:
            texto = self._respuestas.get(timeout=plazo)
        except queue.Empty:
            raise TimeoutError(f"{self.placa} no contesta") from None
        return Respuesta(texto.startswith("ok"), texto)

    def cerrar(self) -> None:
        super().cerrar()
        self.c.disconnect()
        self.c.loop_stop()
