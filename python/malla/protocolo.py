"""El paquete de Meshtastic: cabecera de 16 bytes, AES-CTR y protobuf.

Todo sale del código de la versión fijada del firmware (2.7.26.54e0d8d)
y de sus protobufs (meshtastic/protobufs, commit 6b1ded4):
- cabecera: struct PacketHeader de src/mesh/RadioInterface.h (to, from,
  id, flags, channel, next_hop, relay_node) y máscaras PACKET_FLAGS_*;
- clave por defecto: defaultpsk de src/mesh/Channels.h; un PSK de un
  byte es un índice que se expande en Channels::getKey();
- hash del canal: XOR del nombre y de la clave (generateHash);
- nonce: id del paquete (64 bits, little endian) y nodo de origen
  (32 bits) (CryptoEngine::initNonce); cifrado AES-CTR;
- mensajes: Data, MeshPacket, Position, User (mesh.proto), Telemetry
  (telemetry.proto) y ServiceEnvelope (mqtt.proto). Se declaran solo
  los campos que usa el libro, con sus números: los bytes son los del
  paquete oficial `meshtastic` sin instalarlo ni compilar .proto.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

from google.protobuf import (descriptor_pb2, descriptor_pool,
                             message_factory)

from .aes import ctr

# ------------------------------------------------------------ cabecera
CABECERA = struct.Struct("<IIIBBBB")   # 16 bytes, little endian
DIFUSION = 0xFFFFFFFF                  # «to» de un mensaje para todos
MASCARA_SALTOS = 0x07
MASCARA_ACK = 0x08
MASCARA_MQTT = 0x10
MASCARA_SALTOS_INICIO = 0xE0
HOP_MAX = 7                            # MeshTypes.h: tres bits

DEFAULT_PSK = bytes([0xD4, 0xF1, 0xBB, 0x3A, 0x20, 0x29, 0x07, 0x59,
                     0xF0, 0xBC, 0xFF, 0xAB, 0xCF, 0x4E, 0x69, 0x01])

# Números de puerto (portnums.proto)
PUERTOS = {1: "TEXT_MESSAGE_APP", 3: "POSITION_APP",
           4: "NODEINFO_APP", 5: "ROUTING_APP", 64: "SERIAL_APP",
           65: "STORE_FORWARD_APP", 66: "RANGE_TEST_APP",
           67: "TELEMETRY_APP", 70: "TRACEROUTE_APP",
           71: "NEIGHBORINFO_APP"}
PUERTO = {v: k for k, v in PUERTOS.items()}


@dataclass
class Cabecera:
    destino: int
    origen: int
    id: int
    saltos: int            # hop_limit: los que le quedan
    quiere_ack: bool
    via_mqtt: bool
    saltos_inicio: int     # hop_start: con los que salió
    canal: int             # hash del canal (un byte)
    siguiente: int = 0     # next_hop (0: inundación)
    retransmisor: int = 0  # relay_node: último byte del que retransmite

    @property
    def saltos_hechos(self) -> int:
        return self.saltos_inicio - self.saltos

    def a_bytes(self) -> bytes:
        if not (0 <= self.saltos <= HOP_MAX
                and 0 <= self.saltos_inicio <= HOP_MAX):
            raise ValueError("hop_limit y hop_start van de 0 a 7")
        flags = (self.saltos & MASCARA_SALTOS) \
            | (MASCARA_ACK if self.quiere_ack else 0) \
            | (MASCARA_MQTT if self.via_mqtt else 0) \
            | (self.saltos_inicio << 5)
        return CABECERA.pack(self.destino, self.origen, self.id, flags,
                             self.canal, self.siguiente,
                             self.retransmisor)

    @classmethod
    def de_bytes(cls, b: bytes) -> "Cabecera":
        if len(b) < CABECERA.size:
            raise ValueError("faltan bytes: la cabecera tiene 16")
        to, fr, pid, f, canal, sig, ret = CABECERA.unpack_from(b)
        return cls(to, fr, pid, f & MASCARA_SALTOS,
                   bool(f & MASCARA_ACK), bool(f & MASCARA_MQTT),
                   (f & MASCARA_SALTOS_INICIO) >> 5, canal, sig, ret)


# --------------------------------------------------- canales y cifrado
def expandir_psk(psk: bytes) -> bytes:
    """PSK vacío o 0: sin cifrar; de un byte: índice sobre la clave por
    defecto (1 = tal cual, 2 = último byte + 1…); si no, la clave."""
    if len(psk) == 0 or psk == b"\0":
        return b""
    if len(psk) == 1:
        k = bytearray(DEFAULT_PSK)
        k[-1] = (k[-1] + psk[0] - 1) & 0xFF
        return bytes(k)
    if len(psk) < 16:
        return psk.ljust(16, b"\0")
    if 16 < len(psk) < 32:
        return psk.ljust(32, b"\0")
    return psk


def hash_canal(nombre: str, psk: bytes) -> int:
    """XOR de los bytes del nombre y de la clave expandida."""
    h = 0
    for b in nombre.encode("utf-8") + expandir_psk(psk):
        h ^= b
    return h


def nonce(origen: int, id_paquete: int) -> bytes:
    """id en 64 bits little endian, origen en 32 bits y 4 ceros."""
    return struct.pack("<QI", id_paquete, origen) + bytes(4)


def cifrar(clave: bytes, origen: int, id_paquete: int, datos: bytes):
    """AES-CTR: cifra y descifra. Sin clave, los datos van en claro."""
    if not clave:
        return datos
    return ctr(clave, nonce(origen, id_paquete), datos)


descifrar = cifrar


# --------------------------------------------- protobuf sin compilador
_T = descriptor_pb2.FieldDescriptorProto
_TIPOS = {"fixed32": _T.TYPE_FIXED32, "sfixed32": _T.TYPE_SFIXED32,
          "uint32": _T.TYPE_UINT32, "int32": _T.TYPE_INT32,
          "bool": _T.TYPE_BOOL, "float": _T.TYPE_FLOAT,
          "bytes": _T.TYPE_BYTES, "string": _T.TYPE_STRING,
          "enum": _T.TYPE_ENUM, "msg": _T.TYPE_MESSAGE}
_N = ".meshtastic."

# mensaje: [(campo, número, tipo, tipo referido, oneof)]
_MENSAJES = {
    "Data": [("portnum", 1, "enum", _N + "PortNum", None),
             ("payload", 2, "bytes", None, None),
             ("want_response", 3, "bool", None, None),
             ("dest", 4, "fixed32", None, None),
             ("source", 5, "fixed32", None, None),
             ("request_id", 6, "fixed32", None, None),
             ("reply_id", 7, "fixed32", None, None),
             ("emoji", 8, "fixed32", None, None),
             ("bitfield", 9, "uint32", None, None)],
    "MeshPacket": [("from", 1, "fixed32", None, None),
                   ("to", 2, "fixed32", None, None),
                   ("channel", 3, "uint32", None, None),
                   ("decoded", 4, "msg", _N + "Data", 0),
                   ("encrypted", 5, "bytes", None, 0),
                   ("id", 6, "fixed32", None, None),
                   ("rx_time", 7, "fixed32", None, None),
                   ("rx_snr", 8, "float", None, None),
                   ("hop_limit", 9, "uint32", None, None),
                   ("want_ack", 10, "bool", None, None),
                   ("rx_rssi", 12, "int32", None, None),
                   ("via_mqtt", 14, "bool", None, None),
                   ("hop_start", 15, "uint32", None, None),
                   ("next_hop", 18, "uint32", None, None),
                   ("relay_node", 19, "uint32", None, None)],
    "Position": [("latitude_i", 1, "sfixed32", None, None),
                 ("longitude_i", 2, "sfixed32", None, None),
                 ("altitude", 3, "int32", None, None),
                 ("time", 4, "fixed32", None, None),
                 ("sats_in_view", 19, "uint32", None, None),
                 ("precision_bits", 23, "uint32", None, None)],
    "User": [("id", 1, "string", None, None),
             ("long_name", 2, "string", None, None),
             ("short_name", 3, "string", None, None)],
    "DeviceMetrics": [("battery_level", 1, "uint32", None, None),
                      ("voltage", 2, "float", None, None),
                      ("channel_utilization", 3, "float", None, None),
                      ("air_util_tx", 4, "float", None, None),
                      ("uptime_seconds", 5, "uint32", None, None)],
    "EnvironmentMetrics": [("temperature", 1, "float", None, None),
                           ("relative_humidity", 2, "float", None,
                            None),
                           ("barometric_pressure", 3, "float", None,
                            None)],
    "Telemetry": [("time", 1, "fixed32", None, None),
                  ("device_metrics", 2, "msg", _N + "DeviceMetrics", 0),
                  ("environment_metrics", 3, "msg",
                   _N + "EnvironmentMetrics", 0)],
    "ServiceEnvelope": [("packet", 1, "msg", _N + "MeshPacket", None),
                        ("channel_id", 2, "string", None, None),
                        ("gateway_id", 3, "string", None, None)],
}
_ONEOF = {"MeshPacket": "payload_variant", "Telemetry": "variant"}


def _crear_clases() -> dict:
    """Describe los mensajes en un FileDescriptorProto y da clases."""
    f = descriptor_pb2.FileDescriptorProto(
        name="libro_meshtastic.proto", package="meshtastic",
        syntax="proto3")
    e = f.enum_type.add(name="PortNum")
    e.value.add(name="UNKNOWN_APP", number=0)
    for n, nombre in sorted(PUERTOS.items()):
        e.value.add(name=nombre, number=n)
    for nombre, campos in _MENSAJES.items():
        m = f.message_type.add(name=nombre)
        if nombre in _ONEOF:
            m.oneof_decl.add(name=_ONEOF[nombre])
        for campo, num, tipo, ref, oneof in campos:
            c = m.field.add(name=campo, number=num, type=_TIPOS[tipo],
                            label=_T.LABEL_OPTIONAL)
            if ref:
                c.type_name = ref
            if oneof is not None:
                c.oneof_index = oneof
    pool = descriptor_pool.DescriptorPool()
    pool.Add(f)
    return {n: message_factory.GetMessageClass(
        pool.FindMessageTypeByName("meshtastic." + n))
        for n in _MENSAJES}


PB = _crear_clases()
Data, MeshPacket = PB["Data"], PB["MeshPacket"]
Position = PB["Position"]
User, Telemetry = PB["User"], PB["Telemetry"]
ServiceEnvelope = PB["ServiceEnvelope"]


# --------------------------------------------------- paquetes completos
def construir_aire(cab: Cabecera, datos, clave: bytes) -> bytes:
    """Lo que emite la radio: cabecera en claro + Data cifrado."""
    claro = datos.SerializeToString()
    return cab.a_bytes() + cifrar(clave, cab.origen, cab.id, claro)


def leer_aire(paquete: bytes, claves: dict[int, bytes]):
    """Separa la cabecera, elige la clave por el hash del canal y
    descifra. Devuelve (Cabecera, Data), o (Cabecera, None)."""
    cab = Cabecera.de_bytes(paquete)
    clave = claves.get(cab.canal)
    if clave is None:
        return cab, None
    claro = descifrar(clave, cab.origen, cab.id,
                      paquete[CABECERA.size:])
    try:
        return cab, Data.FromString(claro)
    except Exception:   # noqa: BLE001 - clave errónea: no es protobuf
        return cab, None


def carga_legible(d) -> dict:
    """Convierte el Data descifrado en un dict según su puerto."""
    puerto = PUERTOS.get(d.portnum, str(d.portnum))
    r = {"puerto": puerto}
    if puerto == "TEXT_MESSAGE_APP":
        r["texto"] = d.payload.decode("utf-8", "replace")
    elif puerto == "POSITION_APP":
        p = Position.FromString(d.payload)
        r.update(lat=p.latitude_i * 1e-7, lon=p.longitude_i * 1e-7,
                 alt_m=p.altitude, sats=p.sats_in_view)
    elif puerto == "TELEMETRY_APP":
        t = Telemetry.FromString(d.payload)
        if t.WhichOneof("variant") == "environment_metrics":
            e = t.environment_metrics
            r.update(temperatura_c=round(e.temperature, 2),
                     humedad_pct=round(e.relative_humidity, 1),
                     presion_hpa=round(e.barometric_pressure, 1))
        elif t.WhichOneof("variant") == "device_metrics":
            m = t.device_metrics
            r.update(bateria_pct=m.battery_level,
                     tension_v=round(m.voltage, 3),
                     uso_canal_pct=round(m.channel_utilization, 2),
                     uso_tx_pct=round(m.air_util_tx, 2))
    elif puerto == "NODEINFO_APP":
        u = User.FromString(d.payload)
        r.update(id=u.id, nombre=u.long_name, corto=u.short_name)
    else:
        r["bytes"] = d.payload.hex()
    return r


def leer_sobre_mqtt(datos: bytes, claves: dict[str, bytes]) -> dict:
    """Decodifica un ServiceEnvelope publicado en …/2/e/CANAL/!nodo."""
    s = ServiceEnvelope.FromString(datos)
    p = s.packet
    origen = getattr(p, "from")          # «from» es palabra reservada
    res = {"canal": s.channel_id, "pasarela": s.gateway_id,
           "de": f"!{origen:08x}", "a": f"!{p.to:08x}", "id": p.id,
           "saltos": p.hop_limit, "saltos_inicio": p.hop_start,
           "snr": p.rx_snr, "rssi": p.rx_rssi}
    cual = p.WhichOneof("payload_variant")
    if cual == "decoded":
        d = p.decoded
    elif cual == "encrypted":
        clave = claves.get(s.channel_id)
        if clave is None:
            res["cifrado"] = True
            return res
        d = Data.FromString(descifrar(clave, origen, p.id, p.encrypted))
    else:
        return res
    res.update(carga_legible(d))
    return res
