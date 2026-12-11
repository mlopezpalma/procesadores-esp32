"""Decodificador de las tramas UART del HLK-LD2410 (capítulo 22).

Formato (protocolo serie de Hi-Link V1.02 y V1.07):
- Datos: F4 F3 F2 F1 | longitud (2 B, little endian) | tipo (0x01
  ingeniería, 0x02 básico) | 0xAA | blanco | 0x55 | 0x00 | F8 F7 F6 F5.
- Blanco básico (9 B): estado, distancia en movimiento (cm, 2 B),
  energía en movimiento, distancia en reposo (cm, 2 B), energía en
  reposo, distancia de detección (cm, 2 B).
- Ingeniería: además, puerta máxima en movimiento N, puerta máxima en
  reposo M, N + 1 energías en movimiento, M + 1 energías en reposo y
  bytes adicionales (fotosensible y pin OUT en la V1.07).
- Órdenes y respuestas: FD FC FB FA | longitud | palabra (2 B) |
  valor | 04 03 02 01. La respuesta lleva la palabra | 0x0100.
"""
from __future__ import annotations

import struct

CAB_DATOS, FIN_DATOS = bytes.fromhex("F4F3F2F1"), bytes.fromhex("F8F7F6F5")
CAB_ORDEN, FIN_ORDEN = bytes.fromhex("FDFCFBFA"), bytes.fromhex("04030201")
ESTADOS = {0: "nadie", 1: "en movimiento", 2: "en reposo",
           3: "movimiento y reposo"}


def orden(palabra, valor=b""):
    """Trama de una orden: palabra de 2 bytes y su valor."""
    cuerpo = struct.pack("<H", palabra) + valor
    return CAB_ORDEN + struct.pack("<H", len(cuerpo)) + cuerpo + FIN_ORDEN


HABILITAR = orden(0x00FF, b"\x01\x00")    # entrar en configuración
TERMINAR = orden(0x00FE)                  # salir de configuración
INGENIERIA = orden(0x0062)                # activar modo ingeniería


def decodificar_datos(cuerpo):
    """cuerpo: lo que va entre la longitud y F8 F7 F6 F5."""
    if len(cuerpo) < 13 or cuerpo[1] != 0xAA:
        raise ValueError("cabecera interna 0xAA ausente")
    if cuerpo[-2] != 0x55 or cuerpo[-1] != 0x00:
        raise ValueError("cola 0x55 0x00 ausente")
    tipo = cuerpo[0]
    est, dmov, emov, drep, erep, ddet = struct.unpack_from(
        "<BHBHBH", cuerpo, 2)
    r = {"tipo": "ingeniería" if tipo == 1 else "básico",
         "estado": est, "texto": ESTADOS.get(est, "?"),
         "dist_mov_cm": dmov, "energia_mov": emov,
         "dist_rep_cm": drep, "energia_rep": erep,
         "dist_det_cm": ddet}
    if tipo == 1:
        n, m = cuerpo[11], cuerpo[12]
        r["energias_mov"] = list(cuerpo[13:14 + n])
        r["energias_rep"] = list(cuerpo[14 + n:15 + n + m])
        r["extra"] = list(cuerpo[15 + n + m:-2])
    return r


def decodificar_respuesta(cuerpo):
    """cuerpo: palabra (2 B) + estado (2 B) + datos de la respuesta."""
    palabra, estado = struct.unpack_from("<HH", cuerpo)
    return {"orden": palabra & 0xFEFF, "ok": estado == 0,
            "datos": bytes(cuerpo[4:])}


class Lector:
    """Recibe bytes sueltos del puerto serie y devuelve tramas enteras.

    Busca la cabecera, lee la longitud, espera a tener la trama entera
    y comprueba el final. Si algo no cuadra, descarta un byte y vuelve
    a buscar: así se resincroniza tras un byte perdido."""

    def __init__(self):
        self.buf = bytearray()

    def meter(self, datos):
        self.buf += datos
        salida = []
        while True:
            i = min((k for k in (self.buf.find(CAB_DATOS),
                                 self.buf.find(CAB_ORDEN)) if k >= 0),
                    default=-1)
            if i < 0:
                del self.buf[:-3]          # guarda un posible inicio
                return salida
            del self.buf[:i]
            if len(self.buf) < 6:
                return salida
            n = struct.unpack_from("<H", self.buf, 4)[0]
            if n > 64:                     # longitud absurda
                del self.buf[:1]
                continue
            if len(self.buf) < 10 + n:
                return salida
            datos = self.buf[:4] == CAB_DATOS
            fin = FIN_DATOS if datos else FIN_ORDEN
            if bytes(self.buf[6 + n:10 + n]) != fin:
                del self.buf[:1]
                continue
            cuerpo = bytes(self.buf[6:6 + n])
            del self.buf[:10 + n]
            try:
                salida.append(decodificar_datos(cuerpo) if datos
                              else decodificar_respuesta(cuerpo))
            except ValueError:
                pass
