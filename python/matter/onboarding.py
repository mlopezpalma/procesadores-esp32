"""Código QR y código manual de puesta en marcha de Matter (cap. 50).

Genera y comprueba los dos formatos del «Onboarding Payload»:
- QR: "MT:" + base38 de 88 bits (11 B) empaquetados del bit menos
  significativo al más significativo.
- Código manual: 11 cifras (o 21 con VID y PID) más el dígito de
  control de Verhoeff.
Fuentes:
- Matter Core Specification 1.2 (CSA), §5.1 «Onboarding Payload» y
  §5.1.7.1 (códigos de acceso prohibidos).
- connectedhomeip (implementación de referencia de la CSA):
  src/setup_payload/SetupPayload.h (anchos de los campos),
  Base38Encode.cpp (alfabeto y trozos de 3 B -> 5 caracteres),
  ManualSetupPayloadGenerator.cpp (trozos del código manual) y
  src/lib/support/verhoeff/Verhoeff10.cpp (tablas de Verhoeff).
"""
from __future__ import annotations

from dataclasses import dataclass

ALFABETO = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ-."   # 38 símbolos
CARACTERES_POR_TROZO = {1: 2, 2: 4, 3: 5}            # kBase38...Chunk
PREFIJO = "MT:"

# Anchos en bits, en el orden en que se empaquetan (SetupPayload.h)
CAMPOS = (("version", 3), ("vid", 16), ("pid", 16), ("flujo", 2),
          ("descubrimiento", 8), ("discriminador", 12),
          ("codigo", 27), ("relleno", 4))
BITS_TOTALES = sum(n for _, n in CAMPOS)              # 88 bits

# Descubrimiento (bits de «rendezvous information»)
SOFTAP, BLE, RED_IP = 1, 2, 4

# Códigos triviales que la especificación prohíbe (§5.1.7.1)
PROHIBIDOS = {int(str(d) * 8) for d in range(10)} | {12345678,
                                                     87654321}

# --- Verhoeff: grupo diédrico D5 (tablas estándar de Verhoeff) ---
_D = [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9], [1, 2, 3, 4, 0, 6, 7, 8, 9, 5],
      [2, 3, 4, 0, 1, 7, 8, 9, 5, 6], [3, 4, 0, 1, 2, 8, 9, 5, 6, 7],
      [4, 0, 1, 2, 3, 9, 5, 6, 7, 8], [5, 9, 8, 7, 6, 0, 4, 3, 2, 1],
      [6, 5, 9, 8, 7, 1, 0, 4, 3, 2], [7, 6, 5, 9, 8, 2, 1, 0, 4, 3],
      [8, 7, 6, 5, 9, 3, 2, 1, 0, 4], [9, 8, 7, 6, 5, 4, 3, 2, 1, 0]]
_P = [1, 5, 7, 6, 2, 8, 3, 0, 9, 4]          # permutación base
_INV = [0, 4, 3, 2, 1, 5, 6, 7, 8, 9]


def _perm(cifra: int, veces: int) -> int:
    for _ in range(veces % 8):        # la permutación tiene orden 8
        cifra = _P[cifra]
    return cifra


def verhoeff(cifras: str) -> str:
    """Dígito de control de Verhoeff de una cadena de cifras."""
    c = 0
    for i, ch in enumerate(reversed(cifras), start=1):
        c = _D[c][_perm(int(ch), i)]
        # i empieza en 1 porque el dígito de control ocupará la 0
    return str(_INV[c])


def verhoeff_valido(cifras_con_control: str) -> bool:
    c = 0
    for i, ch in enumerate(reversed(cifras_con_control)):
        c = _D[c][_perm(int(ch), i)]
    return c == 0


# --- Base38 ---
def base38(datos: bytes) -> str:
    """3 B little-endian -> 5 símbolos (2 B -> 4 y 1 B -> 2)."""
    salida = []
    for i in range(0, len(datos), 3):
        trozo = datos[i:i + 3]
        valor = int.from_bytes(trozo, "little")
        for _ in range(CARACTERES_POR_TROZO[len(trozo)]):
            salida.append(ALFABETO[valor % 38])
            valor //= 38
    return "".join(salida)


def de_base38(texto: str) -> bytes:
    salida = bytearray()
    largo = {v: k for k, v in CARACTERES_POR_TROZO.items()}
    i = 0
    while i < len(texto):
        n = min(5, len(texto) - i)
        if n not in largo:
            raise ValueError("longitud base38 imposible")
        valor = 0
        for ch in reversed(texto[i:i + n]):
            if ch not in ALFABETO:
                raise ValueError(f"símbolo {ch!r} fuera del alfabeto")
            valor = valor * 38 + ALFABETO.index(ch)
        if valor >= 1 << (8 * largo[n]):
            raise ValueError("el trozo no cabe en sus bytes")
        salida += valor.to_bytes(largo[n], "little")
        i += n
    return bytes(salida)


@dataclass
class Carga:
    """Los datos de puesta en marcha de un dispositivo Matter."""
    discriminador: int            # 12 bits
    codigo: int                   # código de acceso (27 bits)
    vid: int = 0xFFF1             # fabricante de prueba
    pid: int = 0x8000             # producto de prueba
    descubrimiento: int = BLE
    flujo: int = 0                # 0 estándar, 1 con acción, 2 propio
    version: int = 0

    def comprobar(self) -> None:
        if not 0 <= self.discriminador < 1 << 12:
            raise ValueError("el discriminador tiene 12 bits")
        if not 1 <= self.codigo <= 99999998 or \
                self.codigo in PROHIBIDOS:
            raise ValueError("código de acceso no permitido")


def empaquetar(c: Carga) -> bytes:
    """Los 88 bits, del menos significativo al más significativo."""
    c.comprobar()
    valores = {"version": c.version, "vid": c.vid, "pid": c.pid,
               "flujo": c.flujo, "descubrimiento": c.descubrimiento,
               "discriminador": c.discriminador, "codigo": c.codigo,
               "relleno": 0}
    acumulado, desplazamiento = 0, 0
    for nombre, bits in CAMPOS:
        acumulado |= (valores[nombre] & ((1 << bits) - 1)) \
            << desplazamiento
        desplazamiento += bits
    return acumulado.to_bytes(BITS_TOTALES // 8, "little")


def desempaquetar(datos: bytes) -> Carga:
    v = int.from_bytes(datos, "little")
    campos = {}
    for nombre, bits in CAMPOS:
        campos[nombre] = v & ((1 << bits) - 1)
        v >>= bits
    campos.pop("relleno")
    return Carga(**campos)


def qr(c: Carga) -> str:
    return PREFIJO + base38(empaquetar(c))


def leer_qr(texto: str) -> Carga:
    if not texto.startswith(PREFIJO):
        raise ValueError("un QR de Matter empieza por MT:")
    return desempaquetar(de_base38(texto[len(PREFIJO):]))


def codigo_manual(c: Carga, largo: bool | None = None) -> str:
    """11 cifras; 21 si el flujo no es estándar o se pide largo."""
    c.comprobar()
    largo = c.flujo != 0 if largo is None else largo
    corto = c.discriminador >> 8               # 4 bits altos
    trozo1 = (corto >> 2) | (int(largo) << 2)
    trozo2 = (c.codigo & 0x3FFF) | ((corto & 3) << 14)
    trozo3 = c.codigo >> 14
    cifras = f"{trozo1}{trozo2:05d}{trozo3:04d}"
    if largo:
        cifras += f"{c.vid:05d}{c.pid:05d}"
    return cifras + verhoeff(cifras)


def leer_codigo_manual(cifras: str) -> dict:
    cifras = cifras.replace("-", "").replace(" ", "")
    if len(cifras) not in (11, 21) or not cifras.isdigit():
        raise ValueError("el código manual tiene 11 o 21 cifras")
    if not verhoeff_valido(cifras):
        raise ValueError("el dígito de control no cuadra")
    t1, t2, t3 = int(cifras[0]), int(cifras[1:6]), int(cifras[6:10])
    res = {"largo": bool(t1 >> 2),
           "discriminador_corto": ((t1 & 3) << 2) | (t2 >> 14),
           "codigo": (t2 & 0x3FFF) | (t3 << 14)}
    if res["largo"]:
        res["vid"], res["pid"] = int(cifras[10:15]), int(cifras[15:20])
    return res


def agrupar(cifras: str) -> str:
    """Grupos 4-3-4 solo para leerlo mejor; los guiones no cuentan."""
    return f"{cifras[:4]}-{cifras[4:7]}-{cifras[7:]}"
