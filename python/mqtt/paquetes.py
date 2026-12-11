"""Codificador y decodificador de paquetes MQTT 3.1.1 y 5.

Sigue las especificaciones de OASIS: MQTT 3.1.1 (2014) y MQTT 5.0
(2019). La cabecera fija tiene un byte de tipo y banderas y la
longitud restante en «entero de bytes variable» (1 a 4 bytes, 7 bits
por byte y el bit 7 como «sigue otro byte»).

Uso:  python -m mqtt.paquetes 30 0d 00 04 61 2f 62 63 68 6f 6c 61 ...
"""
from __future__ import annotations

import struct
import sys

TIPOS = {1: "CONNECT", 2: "CONNACK", 3: "PUBLISH", 4: "PUBACK",
         5: "PUBREC", 6: "PUBREL", 7: "PUBCOMP", 8: "SUBSCRIBE",
         9: "SUBACK", 10: "UNSUBSCRIBE", 11: "UNSUBACK",
         12: "PINGREQ", 13: "PINGRESP", 14: "DISCONNECT", 15: "AUTH"}
CODIGO = {v: k for k, v in TIPOS.items()}
# Banderas obligatorias de la cabecera fija (tabla 2.2 de 3.1.1).
BANDERAS_FIJAS = {"PUBREL": 2, "SUBSCRIBE": 2, "UNSUBSCRIBE": 2}
MAX_LONGITUD = 268_435_455          # 0xFF 0xFF 0xFF 0x7F


class ErrorPaquete(ValueError):
    """Paquete mal formado: el receptor debe cerrar la conexión."""


# --- Entero de bytes variable (longitud restante) ---------------------

def codificar_longitud(n: int) -> bytes:
    """Codifica n (0..268 435 455) en 1 a 4 bytes."""
    if not 0 <= n <= MAX_LONGITUD:
        raise ValueError(f"longitud fuera de rango: {n}")
    salida = bytearray()
    while True:
        byte, n = n % 128, n // 128
        if n > 0:
            byte |= 0x80            # bit 7: detrás viene otro byte
        salida.append(byte)
        if n == 0:
            return bytes(salida)


def decodificar_longitud(datos: bytes, pos: int = 0) -> tuple[int, int]:
    """Devuelve (valor, bytes usados) leyendo desde datos[pos]."""
    valor, multiplicador = 0, 1
    for i in range(4):
        if pos + i >= len(datos):
            raise ErrorPaquete("longitud restante incompleta")
        byte = datos[pos + i]
        valor += (byte & 0x7F) * multiplicador
        if byte & 0x80 == 0:
            return valor, i + 1
        multiplicador *= 128
    raise ErrorPaquete("longitud restante de más de 4 bytes")


# --- Lector de campos -------------------------------------------------

class Lector:
    """Recorre el cuerpo de un paquete y comprueba que no se acaba."""

    def __init__(self, datos: bytes):
        self.datos, self.pos = datos, 0

    def resto(self) -> int:
        return len(self.datos) - self.pos

    def bytes_(self, n: int) -> bytes:
        if n > self.resto():
            raise ErrorPaquete("paquete más corto de lo anunciado")
        b = self.datos[self.pos:self.pos + n]
        self.pos += n
        return b

    def u8(self) -> int:
        return self.bytes_(1)[0]

    def u16(self) -> int:
        return struct.unpack(">H", self.bytes_(2))[0]

    def u32(self) -> int:
        return struct.unpack(">I", self.bytes_(4))[0]

    def varint(self) -> int:
        valor, usados = decodificar_longitud(self.datos, self.pos)
        self.pos += usados
        return valor

    def binario(self) -> bytes:
        return self.bytes_(self.u16())

    def cadena(self) -> str:
        try:
            return self.binario().decode("utf-8")
        except UnicodeDecodeError as e:
            raise ErrorPaquete("cadena UTF-8 no válida") from e


# --- Propiedades de MQTT 5 (tabla 2-4) --------------------------------

PROPIEDADES = {
    0x01: ("payload_format_indicator", "u8"),
    0x02: ("message_expiry_interval", "u32"),
    0x03: ("content_type", "cadena"),
    0x08: ("response_topic", "cadena"),
    0x09: ("correlation_data", "binario"),
    0x0B: ("subscription_identifier", "varint"),
    0x11: ("session_expiry_interval", "u32"),
    0x12: ("assigned_client_identifier", "cadena"),
    0x13: ("server_keep_alive", "u16"),
    0x15: ("authentication_method", "cadena"),
    0x16: ("authentication_data", "binario"),
    0x17: ("request_problem_information", "u8"),
    0x18: ("will_delay_interval", "u32"),
    0x19: ("request_response_information", "u8"),
    0x1A: ("response_information", "cadena"),
    0x1C: ("server_reference", "cadena"),
    0x1F: ("reason_string", "cadena"),
    0x21: ("receive_maximum", "u16"),
    0x22: ("topic_alias_maximum", "u16"),
    0x23: ("topic_alias", "u16"),
    0x24: ("maximum_qos", "u8"),
    0x25: ("retain_available", "u8"),
    0x26: ("user_property", "par"),
    0x27: ("maximum_packet_size", "u32"),
    0x28: ("wildcard_subscription_available", "u8"),
    0x29: ("subscription_identifier_available", "u8"),
    0x2A: ("shared_subscription_available", "u8"),
}
ID_PROPIEDAD = {nombre: k for k, (nombre, _) in PROPIEDADES.items()}


def leer_propiedades(lec: Lector) -> dict:
    """Lee la longitud de propiedades y las propiedades que siguen."""
    longitud = lec.varint()
    fin = lec.pos + longitud
    if fin > len(lec.datos):
        raise ErrorPaquete("propiedades más largas que el paquete")
    props: dict = {}
    while lec.pos < fin:
        ident = lec.varint()
        if ident not in PROPIEDADES:
            raise ErrorPaquete(f"propiedad desconocida 0x{ident:02X}")
        nombre, tipo = PROPIEDADES[ident]
        if tipo == "par":
            valor = (lec.cadena(), lec.cadena())
            props.setdefault(nombre, []).append(valor)
            continue
        valor = getattr(lec, tipo)()
        if nombre == "subscription_identifier":
            props.setdefault(nombre, []).append(valor)
        elif nombre in props:
            raise ErrorPaquete(f"propiedad repetida: {nombre}")
        else:
            props[nombre] = valor
    if lec.pos != fin:
        raise ErrorPaquete("las propiedades no cuadran con su longitud")
    return props


def _cad(s: str | bytes) -> bytes:
    b = s.encode("utf-8") if isinstance(s, str) else s
    return struct.pack(">H", len(b)) + b


def codificar_propiedades(props: dict | None) -> bytes:
    cuerpo = bytearray()
    for nombre, valor in (props or {}).items():
        ident = ID_PROPIEDAD[nombre]
        tipo = PROPIEDADES[ident][1]
        valores = valor if tipo == "par" or (
            nombre == "subscription_identifier"
            and isinstance(valor, list)) else [valor]
        for v in valores:
            cuerpo += codificar_longitud(ident)
            if tipo == "par":
                cuerpo += _cad(v[0]) + _cad(v[1])
            elif tipo == "u8":
                cuerpo.append(v)
            elif tipo == "u16":
                cuerpo += struct.pack(">H", v)
            elif tipo == "u32":
                cuerpo += struct.pack(">I", v)
            elif tipo == "varint":
                cuerpo += codificar_longitud(v)
            else:                       # cadena o binario
                cuerpo += _cad(v)
    return codificar_longitud(len(cuerpo)) + bytes(cuerpo)


# --- Decodificador ----------------------------------------------------

def decodificar(datos: bytes, version: int = 4) -> dict:
    """Decodifica un paquete completo. version: 4 (3.1.1) o 5.

    Devuelve un diccionario con «tipo», «longitud» (restante),
    «tamano» (bytes totales) y los campos del paquete.
    """
    if len(datos) < 2:
        raise ErrorPaquete("paquete de menos de 2 bytes")
    tipo_n, banderas = datos[0] >> 4, datos[0] & 0x0F
    if tipo_n not in TIPOS or (tipo_n == 15 and version != 5):
        raise ErrorPaquete(f"tipo de paquete reservado: {tipo_n}")
    tipo = TIPOS[tipo_n]
    longitud, usados = decodificar_longitud(datos, 1)
    cuerpo = datos[1 + usados:1 + usados + longitud]
    if len(cuerpo) != longitud:
        raise ErrorPaquete("faltan bytes del cuerpo")
    if tipo != "PUBLISH" and banderas != BANDERAS_FIJAS.get(tipo, 0):
        raise ErrorPaquete(f"banderas {banderas:04b} no válidas "
                           f"en {tipo}")
    p = {"tipo": tipo, "longitud": longitud,
         "tamano": 1 + usados + longitud}
    lec = Lector(cuerpo)
    if tipo == "CONNECT":
        version = _connect(lec, p)
    elif tipo == "CONNACK":
        p["sesion_presente"] = bool(lec.u8() & 0x01)
        p["codigo"] = lec.u8()
        if version == 5:
            p["propiedades"] = leer_propiedades(lec)
    elif tipo == "PUBLISH":
        _publish(lec, p, banderas, version)
    elif tipo in ("PUBACK", "PUBREC", "PUBREL", "PUBCOMP"):
        p["id"] = lec.u16()
        if version == 5 and lec.resto():
            p["codigo"] = lec.u8()
            if lec.resto():
                p["propiedades"] = leer_propiedades(lec)
    elif tipo in ("SUBSCRIBE", "UNSUBSCRIBE"):
        p["id"] = lec.u16()
        if version == 5:
            p["propiedades"] = leer_propiedades(lec)
        p["filtros"] = []
        while lec.resto():
            filtro = lec.cadena()
            if tipo == "SUBSCRIBE":
                op = lec.u8()
                p["filtros"].append(_opciones(filtro, op, version))
            else:
                p["filtros"].append(filtro)
        if not p["filtros"]:
            raise ErrorPaquete(f"{tipo} sin ningún filtro")
    elif tipo in ("SUBACK", "UNSUBACK"):
        p["id"] = lec.u16()
        if version == 5:
            p["propiedades"] = leer_propiedades(lec)
        p["codigos"] = list(lec.bytes_(lec.resto()))
    elif tipo in ("DISCONNECT", "AUTH") and version == 5:
        if lec.resto():
            p["codigo"] = lec.u8()
            if lec.resto():
                p["propiedades"] = leer_propiedades(lec)
    if lec.resto():
        raise ErrorPaquete(f"sobran {lec.resto()} bytes en {tipo}")
    p["version"] = version
    return p


def _connect(lec: Lector, p: dict) -> int:
    p["protocolo"] = lec.cadena()
    version = lec.u8()
    if (p["protocolo"], version) not in (("MQTT", 4), ("MQTT", 5),
                                         ("MQIsdp", 3)):
        raise ErrorPaquete(f"protocolo {p['protocolo']} {version}")
    b = lec.u8()
    if b & 0x01:
        raise ErrorPaquete("bit reservado de CONNECT a 1")
    p["sesion_limpia"] = bool(b & 0x02)
    hay_will, will_qos = bool(b & 0x04), (b >> 3) & 0x03
    will_retain = bool(b & 0x20)
    if will_qos == 3 or (not hay_will and (will_qos or will_retain)):
        raise ErrorPaquete("banderas del last will incoherentes")
    p["keep_alive"] = lec.u16()
    if version == 5:
        p["propiedades"] = leer_propiedades(lec)
    p["client_id"] = lec.cadena()
    if hay_will:
        will = {"qos": will_qos, "retain": will_retain}
        if version == 5:
            will["propiedades"] = leer_propiedades(lec)
        will["tema"] = lec.cadena()
        will["mensaje"] = lec.binario()
        p["will"] = will
    if b & 0x80:
        p["usuario"] = lec.cadena()
    if b & 0x40:
        p["clave"] = lec.binario()
    return version


def _publish(lec: Lector, p: dict, banderas: int, version: int):
    p["dup"] = bool(banderas & 0x08)
    p["qos"] = (banderas >> 1) & 0x03
    p["retain"] = bool(banderas & 0x01)
    if p["qos"] == 3:
        raise ErrorPaquete("QoS 3 no existe")
    if p["qos"] == 0 and p["dup"]:
        raise ErrorPaquete("DUP a 1 con QoS 0")
    p["tema"] = lec.cadena()
    if any(c in p["tema"] for c in "+#"):
        raise ErrorPaquete("comodín en el tema de un PUBLISH")
    if p["qos"]:
        p["id"] = lec.u16()
        if p["id"] == 0:
            raise ErrorPaquete("identificador de paquete 0")
    if version == 5:
        p["propiedades"] = leer_propiedades(lec)
    p["carga"] = lec.bytes_(lec.resto())


def _opciones(filtro: str, op: int, version: int) -> dict:
    d = {"filtro": filtro, "qos": op & 0x03}
    if d["qos"] == 3:
        raise ErrorPaquete("QoS 3 en SUBSCRIBE")
    if version == 5:
        d["no_local"] = bool(op & 0x04)
        d["retain_as_published"] = bool(op & 0x08)
        d["retain_handling"] = (op >> 4) & 0x03
        if op & 0xC0:
            raise ErrorPaquete("bits reservados de SUBSCRIBE a 1")
    elif op & 0xFC:
        raise ErrorPaquete("bits reservados de SUBSCRIBE a 1")
    return d


def trocear(flujo: bytes, version: int = 4) -> tuple[list[dict], bytes]:
    """Separa un flujo TCP en paquetes. Devuelve (paquetes, resto).

    El resto son los bytes de un paquete que aún no ha llegado
    entero. Un CONNECT fija la versión de los que le siguen.
    """
    paquetes, pos = [], 0
    while len(flujo) - pos >= 2:
        try:
            longitud, usados = decodificar_longitud(flujo, pos + 1)
        except ErrorPaquete:
            if len(flujo) - pos - 1 < 4:
                break                     # longitud aún incompleta
            raise
        fin = pos + 1 + usados + longitud
        if fin > len(flujo):
            break
        p = decodificar(flujo[pos:fin], version)
        version = p["version"]
        paquetes.append(p)
        pos = fin
    return paquetes, flujo[pos:]


# --- Codificadores (para pruebas y para el capítulo) ------------------

def _cabecera(tipo: str, banderas: int, cuerpo: bytes) -> bytes:
    return (bytes([CODIGO[tipo] << 4 | banderas])
            + codificar_longitud(len(cuerpo)) + cuerpo)


def connect(client_id: str, keep_alive: int = 60, limpia: bool = True,
            usuario: str | None = None, clave: bytes | None = None,
            will: dict | None = None, version: int = 4,
            propiedades: dict | None = None) -> bytes:
    b = (0x02 if limpia else 0)
    if will:
        b |= 0x04 | will.get("qos", 0) << 3
        b |= 0x20 if will.get("retain") else 0
    b |= 0x80 if usuario is not None else 0
    b |= 0x40 if clave is not None else 0
    c = _cad("MQTT") + bytes([version, b]) + struct.pack(">H",
                                                         keep_alive)
    if version == 5:
        c += codificar_propiedades(propiedades)
    c += _cad(client_id)
    if will:
        if version == 5:
            c += codificar_propiedades(will.get("propiedades"))
        c += _cad(will["tema"]) + _cad(will["mensaje"])
    if usuario is not None:
        c += _cad(usuario)
    if clave is not None:
        c += _cad(clave)
    return _cabecera("CONNECT", 0, c)


def publish(tema: str, carga: bytes, qos: int = 0, retain: bool = False,
            ident: int = 0, dup: bool = False, version: int = 4,
            propiedades: dict | None = None) -> bytes:
    c = _cad(tema) + (struct.pack(">H", ident) if qos else b"")
    if version == 5:
        c += codificar_propiedades(propiedades)
    banderas = (8 if dup else 0) | qos << 1 | (1 if retain else 0)
    return _cabecera("PUBLISH", banderas, c + carga)


def subscribe(ident: int, filtros: list[tuple[str, int]],
              version: int = 4) -> bytes:
    c = struct.pack(">H", ident)
    if version == 5:
        c += codificar_propiedades(None)
    for filtro, qos in filtros:
        c += _cad(filtro) + bytes([qos])
    return _cabecera("SUBSCRIBE", 2, c)


def ack(tipo: str, ident: int) -> bytes:
    """PUBACK, PUBREC, PUBREL o PUBCOMP sin código de motivo."""
    return _cabecera(tipo, BANDERAS_FIJAS.get(tipo, 0),
                     struct.pack(">H", ident))


def pingreq() -> bytes:
    return _cabecera("PINGREQ", 0, b"")


def describir(p: dict) -> str:
    """Una línea legible por paquete, para el espía y el capítulo."""
    t = p["tipo"]
    if t == "PUBLISH":
        extra = f" id={p['id']}" if p["qos"] else ""
        return (f"PUBLISH qos={p['qos']} retain={int(p['retain'])}"
                f"{extra} tema={p['tema']} carga={p['carga'][:40]!r}")
    if t == "CONNECT":
        w = f" will={p['will']['tema']}" if "will" in p else ""
        return (f"CONNECT v{p['version']} id={p['client_id']} "
                f"keepalive={p['keep_alive']}s "
                f"limpia={int(p['sesion_limpia'])}{w}")
    if t == "SUBSCRIBE":
        fs = ", ".join(f"{f['filtro']}(qos {f['qos']})"
                       for f in p["filtros"])
        return f"SUBSCRIBE id={p['id']} {fs}"
    campos = [f"{k}={v}" for k, v in p.items()
              if k in ("id", "codigo", "codigos", "sesion_presente")]
    return " ".join([t] + campos)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "-5"]
    crudo = bytes(int(x, 16) for x in args)
    for paq in trocear(crudo, 5 if "-5" in sys.argv else 4)[0]:
        print(describir(paq))
