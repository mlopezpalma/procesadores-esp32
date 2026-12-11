"""Del JSON de la pasarela 77b a una línea de InfluxDB.

Hace lo mismo que la configuración de Telegraf de
infra/registrador/telegraf.conf, para comprobarla en las pruebas:
medida «registrador», etiqueta «nodo» (el segundo nivel del tema
después de libro/registrador) y los campos del JSON; «clase» es un
campo de texto.
"""
from __future__ import annotations

import json

from series.protocolo_lineas import linea

MEDIDA = "registrador"
TEMA = "libro/registrador/+/evento"


def linea_de(tema: str, carga: bytes | str, t_ns: int) -> str | None:
    p = tema.split("/")
    if len(p) != 4 or p[:2] != ["libro", "registrador"] or \
            p[3] != "evento":
        return None
    d = json.loads(carga)
    campos = {k: (float(v) if isinstance(v, (int, float)) and
                  not isinstance(v, bool) else v)
              for k, v in d.items()}   # Telegraf: números como reales
    return linea(MEDIDA, {"nodo": p[2]}, campos, t_ns)
