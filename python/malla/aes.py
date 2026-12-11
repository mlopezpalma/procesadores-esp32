"""AES (FIPS-197) y modo CTR (NIST SP 800-38A) en Python puro.

Es lento (unos miles de bloques por segundo), pero basta para descifrar
paquetes de Meshtastic de menos de 256 bytes y deja ver el algoritmo
entero. Las pruebas usan los vectores de FIPS-197 (apéndice C) y de
SP 800-38A (F.5.1).
"""
from __future__ import annotations


def _xtime(a: int) -> int:
    """Multiplica por x en GF(2⁸) módulo x⁸ + x⁴ + x³ + x + 1."""
    a <<= 1
    return (a ^ 0x11B) & 0xFF if a & 0x100 else a


def _mul(a: int, b: int) -> int:
    r = 0
    while b:
        if b & 1:
            r ^= a
        a, b = _xtime(a), b >> 1
    return r


def _caja_s() -> list[int]:
    """Caja S: inverso en GF(2⁸) seguido de la transformación afín."""
    inv = [0] * 256
    for a in range(1, 256):
        inv[a] = next(b for b in range(1, 256) if _mul(a, b) == 1)
    s = []
    for x in inv:
        y = x
        for k in range(1, 5):
            y ^= ((x << k) | (x >> (8 - k))) & 0xFF
        s.append(y ^ 0x63)
    return s


SBOX = _caja_s()


def expandir_clave(clave: bytes) -> list[list[int]]:
    """Claves de ronda: 11 de 16 bytes en AES-128 y 15 en AES-256."""
    if len(clave) not in (16, 24, 32):
        raise ValueError("la clave AES debe tener 16, 24 o 32 bytes")
    nk = len(clave) // 4
    nr = nk + 6
    w = [list(clave[4 * i:4 * i + 4]) for i in range(nk)]
    rcon = 1
    for i in range(nk, 4 * (nr + 1)):
        t = list(w[i - 1])
        if i % nk == 0:
            t = [SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= rcon
            rcon = _xtime(rcon)
        elif nk > 6 and i % nk == 4:
            t = [SBOX[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - nk], t)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(nr + 1)]


def _mezclar(a: list[int]) -> list[int]:
    """MixColumns de una columna: producto por la matriz 2 3 1 1."""
    return [_mul(a[0], 2) ^ _mul(a[1], 3) ^ a[2] ^ a[3],
            a[0] ^ _mul(a[1], 2) ^ _mul(a[2], 3) ^ a[3],
            a[0] ^ a[1] ^ _mul(a[2], 2) ^ _mul(a[3], 3),
            _mul(a[0], 3) ^ a[1] ^ a[2] ^ _mul(a[3], 2)]


def cifrar_bloque(claves: list[list[int]], bloque: bytes) -> bytes:
    """Cifra 16 bytes; el estado va por columnas, como en FIPS-197."""
    s = [b ^ k for b, k in zip(bloque, claves[0])]
    nr = len(claves) - 1
    for r in range(1, nr + 1):
        s = [SBOX[b] for b in s]                             # SubBytes
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]   # ShiftRows
        if r != nr:
            cols = [s[4 * c:4 * c + 4] for c in range(4)]
            s = sum((_mezclar(col) for col in cols), [])
        s = [b ^ k for b, k in zip(s, claves[r])]       # AddRoundKey
    return bytes(s)


def ctr(clave: bytes, contador: bytes, datos: bytes) -> bytes:
    """Modo contador: cifrar y descifrar son lo mismo (XOR).
    El contador es un entero de 128 bits en big endian."""
    claves = expandir_clave(clave)
    n = int.from_bytes(contador, "big")
    salida = bytearray()
    for i in range(0, len(datos), 16):
        bloque = ((n + i // 16) % (1 << 128)).to_bytes(16, "big")
        flujo = cifrar_bloque(claves, bloque)
        salida += bytes(a ^ b for a, b in zip(datos[i:i + 16], flujo))
    return bytes(salida)
