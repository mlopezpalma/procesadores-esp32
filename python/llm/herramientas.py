"""Uso de herramientas: el modelo elige la orden y la pasarela decide
si se envía (capítulo 71).

El modelo no toca el MQTT. Propone una llamada a una herramienta
(bloque tool_use) y este módulo:
1. comprueba que la herramienta está en la LISTA_BLANCA;
2. valida cada argumento (tipo, rango y placa conocida);
3. solo entonces publica la orden en libro/<placa>/llm/orden;
4. devuelve el resultado al modelo como tool_result (con is_error si
   se rechazó), para que conteste en lenguaje natural.

La placa vuelve a validar la orden al recibirla (proyecto 71f): si la
pasarela fallara, el ESP32 no obedecería algo fuera de rango.
Formato de tool_use y tool_result:
https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from typing import Any, Callable

MAX_RONDAS = 4          # idas y vueltas con el modelo por petición
MAX_ACCIONES = 3        # órdenes que se envían como mucho por petición

SISTEMA = ("Eres el asistente de una casa con placas ESP32. Solo "
           "puedes actuar con las herramientas. Si lo que piden no se "
           "puede hacer con ellas, dilo en una frase. Contesta en "
           "español, en una o dos frases.")


def definiciones(placas: list[str]) -> list[dict]:
    """Herramientas para la API, con esquemas estrictos."""
    placa = {"type": "string", "enum": sorted(placas),
             "description": "Placa que recibe la orden"}
    return [
        {"name": "poner_luz", "strict": True,
         "description": "Pone el brillo de la luz de una placa, "
                        "en tanto por ciento (0 apaga, 100 al máximo).",
         "input_schema": {"type": "object",
                          "properties": {"placa": placa,
                                         "brillo": {"type": "integer"}},
                          "required": ["placa", "brillo"],
                          "additionalProperties": False}},
        {"name": "poner_rele", "strict": True,
         "description": "Enciende o apaga el relé de una placa.",
         "input_schema": {"type": "object",
                          "properties": {
                              "placa": placa,
                              "encendido": {"type": "boolean"}},
                          "required": ["placa", "encendido"],
                          "additionalProperties": False}},
        {"name": "leer_estado", "strict": True,
         "description": "Devuelve el último estado conocido de una "
                        "placa: brillo, relé y temperatura del chip.",
         "input_schema": {"type": "object",
                          "properties": {"placa": placa},
                          "required": ["placa"],
                          "additionalProperties": False}},
    ]


class OrdenRechazada(ValueError):
    """La llamada propuesta no pasa la lista blanca o la validación."""


def _placa(entrada: dict, placas: set[str]) -> str:
    p = entrada.get("placa")
    if p not in placas:
        raise OrdenRechazada(f"placa desconocida: {p!r}")
    return p


def validar(nombre: str, entrada: Any, placas: set[str]) -> dict:
    """Convierte una llamada en una orden para la placa o la rechaza."""
    if not isinstance(entrada, dict):
        raise OrdenRechazada("la entrada no es un objeto")
    if nombre not in LISTA_BLANCA:
        raise OrdenRechazada(f"herramienta no permitida: {nombre}")
    permitidas = LISTA_BLANCA[nombre]
    sobran = set(entrada) - permitidas
    if sobran:
        raise OrdenRechazada(f"argumentos de más: {sorted(sobran)}")
    placa = _placa(entrada, placas)
    if nombre == "poner_luz":
        b = entrada.get("brillo")
        if isinstance(b, bool) or not isinstance(b, int):
            raise OrdenRechazada("brillo debe ser un entero")
        if not 0 <= b <= 100:
            raise OrdenRechazada(f"brillo fuera de 0..100: {b}")
        return {"placa": placa, "orden": "luz", "valor": b}
    if nombre == "poner_rele":
        e = entrada.get("encendido")
        if not isinstance(e, bool):
            raise OrdenRechazada("encendido debe ser true o false")
        return {"placa": placa, "orden": "rele", "valor": int(e)}
    return {"placa": placa, "orden": "estado", "valor": 0}


LISTA_BLANCA: dict[str, set[str]] = {
    "poner_luz": {"placa", "brillo"},
    "poner_rele": {"placa", "encendido"},
    "leer_estado": {"placa"},
}


def tema_orden(placa: str) -> str:
    return f"libro/{placa}/llm/orden"


def tema_estado(placa: str) -> str:
    return f"libro/{placa}/llm/estado"


@dataclass
class Resultado:
    texto: str
    acciones: list[dict] = field(default_factory=list)
    rechazos: list[str] = field(default_factory=list)
    entrada: int = 0        # tokens de entrada, sumando las rondas
    salida: int = 0


class Ordenes:
    """Bucle de uso de herramientas con validación antes de publicar.

    publicar(tema, carga) envía por MQTT; estado(placa) devuelve el
    último estado conocido (dict) o None.
    """

    def __init__(self, cliente, modelo: str, placas: list[str],
                 publicar: Callable[[str, str], None],
                 estado: Callable[[str], dict | None]):
        self.cliente = cliente
        self.modelo = modelo
        self.placas = set(placas)
        self.herramientas = definiciones(placas)
        self.publicar = publicar
        self.estado = estado
        self._n = 0

    def _ejecutar(self, nombre, entrada, res: Resultado) -> str:
        orden = validar(nombre, entrada, self.placas)
        if orden["orden"] == "estado":
            e = self.estado(orden["placa"])
            return json.dumps(e) if e else "sin datos de esa placa"
        if len(res.acciones) >= MAX_ACCIONES:
            raise OrdenRechazada("demasiadas órdenes en una petición")
        self._n += 1
        carga = json.dumps({"orden": orden["orden"],
                            "valor": orden["valor"], "id": self._n})
        self.publicar(tema_orden(orden["placa"]), carga)
        res.acciones.append(orden)
        return f"enviado: {orden['orden']}={orden['valor']}"

    def pedir(self, texto: str) -> Resultado:
        mensajes: list[dict] = [{"role": "user", "content": texto}]
        res = Resultado("")
        for _ in range(MAX_RONDAS):
            r = self.cliente.messages.create(
                model=self.modelo, max_tokens=1024, system=SISTEMA,
                tools=self.herramientas, messages=mensajes)
            res.entrada += r.usage.input_tokens
            res.salida += r.usage.output_tokens
            llamadas = [b for b in r.content if b.type == "tool_use"]
            if r.stop_reason != "tool_use" or not llamadas:
                res.texto = " ".join(b.text for b in r.content
                                     if b.type == "text").strip()
                return res
            mensajes.append({"role": "assistant", "content": r.content})
            resultados = []
            for b in llamadas:
                try:
                    salida = self._ejecutar(b.name, b.input, res)
                    resultados.append({"type": "tool_result",
                                       "tool_use_id": b.id,
                                       "content": salida})
                except OrdenRechazada as e:
                    res.rechazos.append(str(e))
                    resultados.append({"type": "tool_result",
                                       "tool_use_id": b.id,
                                       "content": f"rechazada: {e}",
                                       "is_error": True})
            mensajes.append({"role": "user", "content": resultados})
        res.texto = "No he terminado en el número de pasos permitido."
        return res


class PuenteMqtt:
    """Publica órdenes y guarda el último estado de cada placa."""

    def __init__(self, host: str, puerto: int, placas: list[str]):
        import paho.mqtt.client as mqtt
        self._estados: dict[str, dict] = {}
        self._cerrojo = threading.Lock()
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                             client_id="pasarela-llm")
        self.c.on_message = self._mensaje
        listo = threading.Event()
        self.c.on_connect = lambda *a: listo.set()
        self.c.connect(host, puerto)
        self.c.loop_start()
        if not listo.wait(5):
            raise ConnectionError("no conecta con el broker")
        for p in placas:
            self.c.subscribe(tema_estado(p), 1)

    def _mensaje(self, cli, datos, m):
        placa = m.topic.split("/")[1]
        try:
            with self._cerrojo:
                self._estados[placa] = json.loads(m.payload)
        except ValueError:
            pass

    def publicar(self, tema: str, carga: str) -> None:
        self.c.publish(tema, carga, qos=1).wait_for_publish(5)

    def estado(self, placa: str) -> dict | None:
        with self._cerrojo:
            return self._estados.get(placa)

    def cerrar(self) -> None:
        self.c.loop_stop()
        self.c.disconnect()
