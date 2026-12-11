"""Códigos de instalación de Zigbee 3.0: CRC y clave derivada (cap. 47).

Un código de instalación son 6, 8, 12 o 16 bytes aleatorios seguidos
de un CRC-16 en little endian. El coordinador (el Trust Center) deriva
de él la clave de enlace con el hash AES-MMO (Matyas-Meyer-Oseas) y
cifra con ella la clave de red que envía al dispositivo.

Fuentes:
- CRC-16 del código y ejemplo 83FE D340 … D505 C3B5 (CRC 0xB5C3
  escrito en little endian): Silicon Labs AN1089, §4.4, y ZigBee Smart
  Energy Profile Specification (ZigBee Alliance, 2008), anexo C: el
  hash del código de 16 bytes con su CRC da
  66B6900981E1EE3CA4206B6B861C02BB, y el de 12 bytes 83FE…39FF 4C12
  da 58C1828CF7F1C3FE29E7B1024AD84BFA.
- Hash MMO y su relleno: Zigbee Specification 05-3474-21, anexo B.6.
- Tamaños admitidos en ESP-IDF: ESP_ZB_IC_TYPE_48/64/96/128 (8, 10, 14 y
  18 bytes con el CRC), en esp_zigbee_secur.h.
"""
from __future__ import annotations

from .aes128 import cifrar_bloque

LONGITUDES = (6, 8, 12, 16)


def crc16_x25(datos: bytes) -> int:
    """CRC-16/X-25: polinomio 0x1021 reflejado (0x8408), valor
    inicial 0xFFFF y XOR final 0xFFFF."""
    crc = 0xFFFF
    for b in datos:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
    return crc ^ 0xFFFF


def con_crc(codigo: bytes) -> bytes:
    """Añade el CRC en little endian, como se imprime en la etiqueta."""
    if len(codigo) not in LONGITUDES:
        raise ValueError("el código tiene 6, 8, 12 o 16 bytes")
    return codigo + crc16_x25(codigo).to_bytes(2, "little")


def comprobar(etiqueta: bytes) -> bytes:
    """Devuelve el código sin el CRC si este es correcto; si no,
    lanza ValueError."""
    codigo, crc = etiqueta[:-2], int.from_bytes(etiqueta[-2:], "little")
    if len(codigo) not in LONGITUDES or crc16_x25(codigo) != crc:
        raise ValueError("CRC del código de instalación incorrecto")
    return codigo


def hash_mmo(mensaje: bytes) -> bytes:
    """Hash AES-MMO de 128 bits: hᵢ = E(hᵢ₋₁, Mᵢ) ⊕ Mᵢ con h₀ = 0.
    Relleno: un bit 1, ceros hasta 14 bytes módulo 16 y la longitud
    en bits en 16 bits big endian (mensajes de menos de 2¹⁶ bits)."""
    bits = len(mensaje) * 8
    if bits >= 1 << 16:
        raise ValueError("mensaje demasiado largo para este relleno")
    m = mensaje + b"\x80"
    while len(m) % 16 != 14:
        m += b"\x00"
    m += bits.to_bytes(2, "big")
    h = bytes(16)
    for i in range(0, len(m), 16):
        bloque = m[i:i + 16]
        cifrado = cifrar_bloque(h, bloque)
        h = bytes(a ^ b for a, b in zip(cifrado, bloque))
    return h


def clave_de_enlace(etiqueta: bytes) -> bytes:
    """Clave de enlace que deriva el Trust Center: el hash MMO del
    código completo, CRC incluido (así salen los vectores)."""
    comprobar(etiqueta)
    return hash_mmo(etiqueta)
