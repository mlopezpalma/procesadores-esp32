"""Flujos de Node-RED del capítulo 63 (repo/node-red/*.json).

Un flujo exportado es una lista de nodos en JSON. Cada nodo tiene
«id», «type» y, si está en una pestaña o un subflujo, «z»; los que
tienen salidas llevan «wires», una lista por salida con los «id» de
destino. Los nodos de configuración (broker, servidor de Home
Assistant, base de datos…) no tienen «z» y los comparten las
pestañas que los nombran.

Este módulo los carga, los une en un solo flows.json y comprueba su
estructura. Lo usan las pruebas y el texto:

    python -m nodered.flujos                 # comprueba todos
    python -m nodered.flujos --unir flows.json
    python -m nodered.flujos --sincronizar   # funciones/*.js → JSON
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

NODE_RED = Path(__file__).resolve().parents[2] / "node-red"
FUNCIONES = NODE_RED / "funciones"

# Temas MQTT del libro: lo que se suscribe o publica un flujo tiene
# que encajar en uno de estos (+ es un nivel, # el resto).
TEMAS_LIBRO = [
    "libro/+/temperatura",          # 59b: {"temp","n","rssi"}
    "libro/+/estado",               # online | offline, last will
    "libro/+/rele",                 # ON | OFF retenido
    "libro/+/rele/set",             # ON | OFF | TOGGLE
    "libro/+/info",
    "libro/sdm120/+/estado",        # pasarela 55d
    "malla/+/+",                    # pasarela Meshtastic (52)
    "malla/+/bateria",              # la añade el flujo de pasarelas
    "esp32pc/+/medida",             # 57b
    "homeassistant/device/+/config",  # descubrimiento por dispositivo
]

# Tipos de nodo y el paquete que los trae (package.json de node-red/).
# Los del núcleo de Node-RED 5.0.10 van con el paquete «node-red».
TIPOS = {
    "node-red": {
        "tab", "subflow", "inject", "debug", "function", "change",
        "switch", "template", "join", "split", "rbe", "trigger",
        "delay", "json", "catch", "status", "link in", "link out",
        "mqtt in", "mqtt out", "mqtt-broker", "http in",
        "http response", "http request", "websocket in",
        "websocket out", "websocket-listener", "udp in", "udp out",
        "tls-config"},
    "@flowfuse/node-red-dashboard": {
        "ui-base", "ui-page", "ui-group", "ui-theme", "ui-gauge",
        "ui-chart", "ui-switch", "ui-button", "ui-text"},
    "node-red-contrib-home-assistant-websocket": {
        "server", "server-state-changed", "api-call-service",
        "api-current-state", "trigger-state"},
    "node-red-contrib-influxdb": {"influxdb", "influxdb out",
                                  "influxdb batch"},
    "node-red-node-sqlite": {"sqlite", "sqlitedb"},
    "node-red-contrib-telegrambot": {"telegram bot", "telegram sender"},
    "node-red-node-email": {"e-mail"},
    "node-red-node-serialport": {"serial-port", "serial in",
                                 "serial out"},
    "node-red-contrib-modbus": {"modbus-client", "modbus-read",
                                "modbus-flex-getter"},
}


def archivos() -> list[Path]:
    return sorted(NODE_RED.glob("*.json"))


def flujos() -> list[Path]:
    return [a for a in archivos() if a.name != "package.json"]


def cargar(ruta: Path) -> list[dict]:
    return json.loads(ruta.read_text(encoding="utf-8"))


def es_config(n: dict) -> bool:
    """Nodo de configuración: sin pestaña y sin cables."""
    return "z" not in n and n["type"] not in ("tab", "subflow")


def unir(rutas: list[Path] | None = None) -> list[dict]:
    """Un solo flows.json. Los nodos de configuración con el mismo id
    salen una vez; si dos archivos los definen distinto, es un error."""
    vistos: dict[str, dict] = {}
    salida = []
    for r in rutas or flujos():
        for n in cargar(r):
            if n["id"] in vistos:
                if vistos[n["id"]] != n:
                    raise ValueError(f"{r.name}: {n['id']} definido "
                                     "distinto en otro archivo")
                continue
            vistos[n["id"]] = n
            salida.append(n)
    return salida


def tema_encaja(tema: str, patron: str) -> bool:
    """¿El tema (con comodines o sin ellos) cae dentro del patrón?"""
    t, p = tema.split("/"), patron.split("/")
    if len(t) != len(p):
        return False
    # «+» del patrón admite cualquier nivel (también un «+» del
    # tema); un nivel fijo del patrón exige el mismo texto.
    return all(b == "+" or a == b for a, b in zip(t, p))


def tema_del_libro(tema: str) -> bool:
    return any(tema_encaja(tema, p) for p in TEMAS_LIBRO)


def funcion_de(n: dict) -> Path:
    """Cada nodo function se llama como su archivo de funciones/."""
    return FUNCIONES / f"{n['name']}.js"


def sincronizar() -> int:
    """Copia funciones/*.js al campo func de cada nodo function."""
    cambiados = 0
    for r in flujos():
        nodos = cargar(r)
        for n in nodos:
            if n["type"] == "function":
                codigo = funcion_de(n).read_text(encoding="utf-8")
                if n["func"] != codigo:
                    n["func"] = codigo
                    cambiados += 1
        r.write_text(json.dumps(nodos, ensure_ascii=False, indent=1)
                     + "\n", encoding="utf-8")
    return cambiados


def comprobar(nodos: list[dict], nombre: str = "") -> list[str]:
    """Fallos de estructura de un archivo de flujo."""
    fallos = []
    ids = [n["id"] for n in nodos]
    repetidos = {i for i in ids if ids.count(i) > 1}
    if repetidos:
        fallos.append(f"{nombre}: ids repetidos {sorted(repetidos)}")
    por_id = {n["id"]: n for n in nodos}
    contenedores = {n["id"] for n in nodos
                    if n["type"] in ("tab", "subflow")}
    conocidos = set().union(*TIPOS.values())
    for n in nodos:
        tipo = n["type"]
        if tipo.startswith("subflow:"):
            if tipo[8:] not in por_id:
                fallos.append(f"{nombre}: {n['id']} usa un subflujo "
                              "que no está en el archivo")
        elif tipo not in conocidos:
            fallos.append(f"{nombre}: tipo sin paquete: {tipo}")
        if "z" in n and n["z"] not in contenedores:
            fallos.append(f"{nombre}: {n['id']} en una pestaña "
                          f"inexistente ({n['z']})")
        for salida in n.get("wires", []):
            for destino in salida:
                if destino not in por_id:
                    fallos.append(f"{nombre}: {n['id']} → {destino} "
                                  "no existe")
                elif por_id[destino].get("z") != n.get("z"):
                    fallos.append(f"{nombre}: {n['id']} → {destino} "
                                  "cruza de pestaña")
        if tipo == "function" and "outputs" in n:
            if len(n["wires"]) != int(n["outputs"]):
                fallos.append(f"{nombre}: {n['id']} con {n['outputs']} "
                              f"salidas y {len(n['wires'])} cables")
        # referencias a nodos de configuración
        for clave in ("broker", "server", "group", "page", "ui",
                      "theme", "mydb", "bot", "influxdb", "serial"):
            ref = n.get(clave)
            if isinstance(ref, str) and ref and ref not in por_id \
                    and not ref.startswith("${"):   # nombre de equipo
                fallos.append(f"{nombre}: {n['id']}.{clave} → {ref} "
                              "no existe")
        # credenciales: solo variables de entorno, nunca el secreto
        for k, v in (n.get("credentials") or {}).items():
            if not re.fullmatch(r"\$\{\w+\}", str(v)):
                fallos.append(f"{nombre}: {n['id']}.credentials.{k} no "
                              "es una variable ${…}")
        if tipo in ("mqtt in", "mqtt out") and n.get("topic"):
            if not tema_del_libro(n["topic"]):
                fallos.append(f"{nombre}: tema ajeno al libro "
                              f"{n['topic']}")
    return fallos


def principal(argv: list[str]) -> int:
    if argv[:1] == ["--sincronizar"]:
        print(f"{sincronizar()} funciones actualizadas")
        return 0
    if argv[:1] == ["--unir"]:
        nodos = unir()
        Path(argv[1]).write_text(json.dumps(nodos, ensure_ascii=False,
                                            indent=1), encoding="utf-8")
        print(f"{len(nodos)} nodos en {argv[1]}")
        return 0
    fallos = []
    for r in flujos():
        fallos += comprobar(cargar(r), r.name)
    for f in fallos:
        print("NO  " + f)
    print("OK" if not fallos else f"{len(fallos)} fallos")
    return 1 if fallos else 0


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))
