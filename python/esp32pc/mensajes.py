"""Lo que viaja entre el ESP32 y el PC, igual por cualquier camino.

Una Medida es lo que manda la placa (57a en binario; 57b y 41b en
JSON). Una Orden es lo que manda el PC: «led 1», «periodo 500».
Cada transporte traduce sus bytes a estos objetos, y el resto del
programa (registro, gráfica, aplicación del capítulo 58) no sabe
si la medida llegó por un cable, por MQTT o por Bluetooth.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass, field

CODIGOS = {"led": 1, "periodo": 2}        # los de 57a (O_LED...)
LIMITES = {"led": (0, 1), "periodo": (50, 60000)}


@dataclass
class Medida:
    t_ms: int                 # reloj de la placa (millis())
    temp: float | None        # °C; None si la placa no lo sabe
    led: bool = False
    id: str = ""              # placa que la envía
    origen: str = ""          # transporte: serie, mqtt, udp...
    t_pc: float = field(default_factory=time.time)   # llegada al PC

    def a_json(self) -> str:
        return json.dumps(asdict(self), ensure_ascii=False)

    @classmethod
    def de_json(cls, texto: str | bytes, origen: str = "") -> "Medida":
        """JSON de 57b ({"t_ms", "temp"}) o de 41b ({"uptime_s",
        "temperatura"}). Lanza ValueError si no es una medida."""
        try:
            d = json.loads(texto)
        except json.JSONDecodeError as e:
            raise ValueError(f"no es JSON: {e}") from None
        if not isinstance(d, dict):
            raise ValueError("el JSON no es un objeto")
        temp = d.get("temp", d.get("temperatura"))
        if "t_ms" in d:
            t_ms = int(d["t_ms"])
        elif "uptime_s" in d:
            t_ms = int(d["uptime_s"]) * 1000
        else:
            raise ValueError("falta t_ms (o uptime_s)")
        return cls(t_ms=t_ms,
                   temp=None if temp is None else float(temp),
                   led=bool(d.get("led", False)),
                   id=str(d.get("id", d.get("placa", ""))),
                   origen=origen)


@dataclass(frozen=True)
class Orden:
    codigo: str               # "led" o "periodo"
    valor: int

    def __post_init__(self) -> None:
        if self.codigo not in CODIGOS:
            raise ValueError(f"orden desconocida: {self.codigo}")
        lo, hi = LIMITES[self.codigo]
        if not lo <= self.valor <= hi:
            raise ValueError(f"{self.codigo}: {self.valor} fuera de "
                             f"[{lo}, {hi}]")

    def texto(self) -> str:
        """Forma de texto de 57b: «led 1»."""
        return f"{self.codigo} {self.valor}"

    @classmethod
    def de_texto(cls, texto: str) -> "Orden":
        partes = texto.split()
        if len(partes) != 2 or not partes[1].lstrip("-").isdigit():
            raise ValueError(f"orden mal escrita: {texto!r}")
        return cls(partes[0].lower(), int(partes[1]))


@dataclass
class Respuesta:
    ok: bool
    texto: str                # «ok led 1», «error periodo 3»
