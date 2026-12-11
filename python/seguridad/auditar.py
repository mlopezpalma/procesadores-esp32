"""Auditoría automática de seguridad de los proyectos del libro (lista de verificación del capítulo 80).

Recorre repo/proyectos/* y repo/soluciones/* y, en cada uno, comprueba lo que se puede comprobar leyendo el código:

  S1 credenciales fuera del código: si usa la red, incluye secretos.h con __has_include y trae secretos.ejemplo.h
  S2 ninguna clave escrita en el código (WiFi.begin("red", "clave"), setCredentials(…, "clave"))
  S3 TLS sin setInsecure()
  S4 OTA protegida: ArduinoOTA con contraseña, o Update/HTTPUpdate con firma (installSignature)
  S5 MQTT cifrado: el ejemplo de secretos no deja el broker en el 1883 sin TLS (aviso, no fallo: red de casa)

No sustituye a leer el código: un patrón no visto no es una prueba de que no haya fallo.

    python -m seguridad.auditar            # tabla resumen
    python -m seguridad.auditar --json
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
RED = re.compile(r"WiFi\.begin|ETH\.begin|espMqttClient|PubSubClient|HTTPClient|esp_mqtt_client|WebServer|"
                 r"AsyncWebServer|WiFi\.softAP|NetworkClient")
TLS = re.compile(r"NetworkClientSecure|WiFiClientSecure|setCACert|esp_crt_bundle|setCertificate|"
                 r"setClientCert|mqtts://")
INSEGURO = re.compile(r"\bsetInsecure\s*\(")
CLAVE_ESCRITA = re.compile(r'WiFi\.begin\(\s*"[^"]+"\s*,\s*"[^"]+"|setCredentials\(\s*"[^"]*"\s*,\s*"[^"]+"')
OTA = re.compile(r"ArduinoOTA\.begin|Update\.begin|httpUpdate|HTTPUpdate|esp_https_ota|ElegantOTA")
OTA_CLAVE = re.compile(r"ArduinoOTA\.setPassword|setPasswordHash|installSignature|ElegantOTA\.setAuth|"
                       r"ElegantOTA\.begin\([^;]*,[^;]*,")
COMENTARIO = re.compile(r"(?<![:\"])//[^\n]*|/\*.*?\*/", re.S)
HAS_INCLUDE = re.compile(r'__has_include\(\s*"secretos\.h"\s*\)')


@dataclass
class Resultado:
    proyecto: str
    usa_red: bool = False
    usa_tls: bool = False
    ota: bool = False
    fallos: list[str] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)


def _fuentes(p: Path) -> str:
    textos = []
    for f in sorted(p.rglob("*")):
        if f.suffix in (".cpp", ".h", ".c", ".ino", ".hpp") and f.name != "secretos.ejemplo.h" \
                and ".pio" not in f.parts:
            # sin comentarios: «nada de setInsecure()» no es un fallo
            textos.append(COMENTARIO.sub("", f.read_text(encoding="utf-8", errors="replace")))
    return "\n".join(textos)


def auditar_proyecto(p: Path) -> Resultado:
    r = Resultado(p.name)
    src = _fuentes(p)
    ini = (p / "platformio.ini").read_text(encoding="utf-8", errors="replace") if (p / "platformio.ini").exists() else ""
    r.usa_red = bool(RED.search(src))
    r.usa_tls = bool(TLS.search(src))
    r.ota = bool(OTA.search(src))
    ejemplo = next(iter(p.rglob("secretos.ejemplo.h")), None)
    if r.usa_red and "secretos.h" in src and not (HAS_INCLUDE.search(src) and ejemplo):
        r.fallos.append("S1 secretos.h sin __has_include o sin secretos.ejemplo.h")
    if CLAVE_ESCRITA.search(src):
        r.fallos.append("S2 clave escrita en el código")
    if INSEGURO.search(src):
        r.fallos.append("S3 TLS con setInsecure()")
    if r.ota and not (OTA_CLAVE.search(src) or "UPDATE_SIGN" in ini):
        r.fallos.append("S4 OTA sin contraseña ni firma")
    if ejemplo and re.search(r"MQTT_PUERTO\s+1883\b", ejemplo.read_text(encoding="utf-8", errors="replace")):
        r.avisos.append("S5 MQTT en 1883 sin TLS")
    return r


def auditar(repo: Path = REPO) -> list[Resultado]:
    carpetas = sorted(p.parent for c in ("proyectos", "soluciones") for p in (repo / c).glob("*/platformio.ini"))
    return [auditar_proyecto(p) for p in carpetas]


def resumen(res: list[Resultado]) -> dict:
    cuenta = lambda pref: sum(any(f.startswith(pref) for f in r.fallos + r.avisos) for r in res)  # noqa: E731
    return {"proyectos": len(res), "con_red": sum(r.usa_red for r in res), "con_tls": sum(r.usa_tls for r in res),
            "con_ota": sum(r.ota for r in res), "sin_fallos": sum(not r.fallos for r in res),
            **{c: cuenta(c) for c in ("S1", "S2", "S3", "S4", "S5")}}


if __name__ == "__main__":
    res = auditar()
    if "--json" in sys.argv:
        print(json.dumps({"resumen": resumen(res), "proyectos": [asdict(r) for r in res]}, ensure_ascii=False,
                         indent=1))
    else:
        for r in res:
            if r.fallos or r.avisos:
                print(f"{r.proyecto:32} {'; '.join(r.fallos + r.avisos)}")
        print(json.dumps(resumen(res), ensure_ascii=False))
