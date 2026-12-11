"""Una trama Zigbee capa a capa, con sus bytes (capítulo 47).

Construye la parte ZCL de un informe de atributo (Report Attributes) y
cuenta los octetos que añade cada capa por debajo. Fuentes:
- ZCL: estructura de la cabecera y bits del control de trama, como los
  construye ZBOSS (`ZB_ZCL_CONSTRUCT_FRAME_CONTROL` en zb_zcl_common.h:
  tipo en los bits 0-1, fabricante en el 2, dirección en el 3 y
  «sin respuesta por defecto» en el 4); comando 0x0A «Report attribute»
  (zb_zcl_commands.h); tipo de dato 0x29 = entero de 16 bits con signo,
  0x21 = sin signo de 16 bits, 0x10 = booleano (esp_zigbee_zcl_common.h
  de esp-zigbee-lib 1.6.8, la del núcleo 3.3.13).
- APS: Zigbee Specification 05-3474-21, figura 2.2 (control 1, endpoint
  de destino 1, cluster 2, perfil 2, endpoint de origen 1, contador 1).
- NWK: ídem, figura 3.5 (control 2, destino 2, origen 2, radio 1,
  secuencia 1); cabecera auxiliar de seguridad, figura 4.18 (control 1,
  contador de tramas 4, dirección de origen 8, número de clave 1) y MIC
  de 4 octetos con el nivel 0x05 ENC-MIC-32 (tabla 4.30; nwkSecurityLevel
  vale 0x05 por defecto en la tabla de atributos de seguridad del NIB).
- MAC: IEEE Std 802.15.4-2006, §7.2.1 y §7.2.2.2: control 2, secuencia 1,
  PAN de destino 2, direcciones cortas 2 + 2 con compresión de PAN y FCS 2.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass

ZCL_REPORT = 0x0A
TIPO_S16, TIPO_U16, TIPO_BOOL = 0x29, 0x21, 0x10
CAPAS = {                       # octetos que añade cada capa a un informe unicast
    "MAC (cabecera)": 9,
    "NWK (cabecera)": 8,
    "Seguridad NWK (auxiliar)": 14,
    "APS (cabecera)": 8,
    "MIC (seguridad NWK)": 4,
    "MAC (FCS)": 2,
}


def control_zcl(tipo: int = 0, fabricante: bool = False, al_cliente: bool = True,
                sin_respuesta: bool = False) -> int:
    """Byte de control de la cabecera ZCL."""
    return tipo | (fabricante << 2) | (al_cliente << 3) | (sin_respuesta << 4)


def informe_zcl(secuencia: int, atributo: int, tipo: int, valor: int) -> bytes:
    """Carga ZCL de un Report Attributes con un atributo, en little endian."""
    formato = {TIPO_S16: "<h", TIPO_U16: "<H", TIPO_BOOL: "<B"}[tipo]
    return (bytes([control_zcl(), secuencia & 0xFF, ZCL_REPORT])
            + struct.pack("<HB", atributo, tipo) + struct.pack(formato, valor))


def temperatura_a_zcl(grados: float) -> int:
    """MeasuredValue del cluster 0x0402: centésimas de grado en int16."""
    v = round(grados * 100)
    if not -27315 <= v <= 32767:
        raise ValueError("fuera del rango del atributo")
    return v


@dataclass
class Desglose:
    zcl: int
    psdu: int
    por_capa: dict

    @property
    def fraccion_util(self) -> float:
        return self.zcl / self.psdu


def desglose(zcl: bytes) -> Desglose:
    """Octetos de cada capa de una trama unicast cifrada que lleva la carga ZCL dada."""
    capas = dict(CAPAS)
    capas["ZCL"] = len(zcl)
    psdu = sum(capas.values())
    if psdu > 127:
        raise ValueError("no cabe en una trama: hace falta fragmentar en APS")
    return Desglose(len(zcl), psdu, capas)


def max_carga_aps() -> int:
    """Octetos de carga APS que caben en una trama sin fragmentar."""
    return 127 - sum(CAPAS.values())
