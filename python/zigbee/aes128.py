"""AES-128, solo cifrado de un bloque (FIPS-197), en Python puro.

Sirve para derivar la clave de enlace de un código de instalación sin
instalar bibliotecas de criptografía. Es lento y no está protegido contra
ataques de canal lateral: úsalo para aprender y comprobar, no para cifrar
datos de verdad. Se prueba con el vector del apéndice C.1 de FIPS-197.
"""
from __future__ import annotations


def _xtime(a: int) -> int:
    a <<= 1
    return (a ^ 0x11B) & 0xFF if a & 0x100 else a


def _caja_s() -> list[int]:
    """Caja S: inverso en GF(2⁸) seguido de la transformación afín (FIPS-197 §5.1.1)."""
    inv = [0] * 256
    for x in range(1, 256):
        for y in range(1, 256):
            # producto en GF(2⁸)
            a, b, p = x, y, 0
            while b:
                if b & 1:
                    p ^= a
                a, b = _xtime(a), b >> 1
            if p == 1:
                inv[x] = y
                break
    s = []
    for x in range(256):
        b = inv[x]
        r = b
        for k in range(1, 5):
            r ^= ((b << k) | (b >> (8 - k))) & 0xFF
        s.append(r ^ 0x63)
    return s


SBOX = _caja_s()


def _expandir(clave: bytes) -> list[list[int]]:
    w = [list(clave[i:i + 4]) for i in range(0, 16, 4)]
    rcon = 1
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = t[1:] + t[:1]
            t = [SBOX[b] for b in t]
            t[0] ^= rcon
            rcon = _xtime(rcon)
        w.append([a ^ b for a, b in zip(w[i - 4], t)])
    return w


def cifrar_bloque(clave: bytes, bloque: bytes) -> bytes:
    """Cifra 16 bytes con una clave de 16 bytes."""
    if len(clave) != 16 or len(bloque) != 16:
        raise ValueError("AES-128: clave y bloque de 16 bytes")
    w = _expandir(clave)
    s = [bloque[c * 4 + r] ^ w[c][r] for c in range(4) for r in range(4)]  # por columnas
    for ronda in range(1, 11):
        s = [SBOX[b] for b in s]                                           # SubBytes
        s = [s[((c + r) % 4) * 4 + r] for c in range(4) for r in range(4)]  # ShiftRows
        if ronda < 10:                                                     # MixColumns
            n = []
            for c in range(4):
                a = s[c * 4:c * 4 + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                n += [a[i] ^ t ^ _xtime(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = n
        s = [s[c * 4 + r] ^ w[ronda * 4 + c][r] for c in range(4) for r in range(4)]
    return bytes(s)
