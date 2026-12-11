"""1-Wire: generador de trazas, CRC-8, búsqueda de ROM y decodificador.

Un solo hilo, DQ, de drenador abierto con pull-up. Todo lo marca
el maestro bajando la línea; la duración del nivel bajo dice qué
es cada cosa (tiempos de la nota de aplicación AN126 de Maxim,
velocidad estándar, en µs):

  reinicio:   bajo H = 480, soltar, el esclavo responde con el
              pulso de presencia (bajo 60-240 µs) y espera J
  escribir 1: bajo A = 6,  soltar B = 64
  escribir 0: bajo C = 60, soltar D = 10
  leer:       bajo A = 6,  soltar; el maestro mira DQ a los
              A + E = 15 µs: si un esclavo la retiene a 0, es un 0

Así que el decodificador solo tiene que medir cada pulso bajo:
más de unos 400 µs es un reinicio; más de 15 µs, un 0; menos,
un 1. Los bytes van con el bit menos significativo primero.

Errores que señala: reinicio sin presencia, pulso bajo de duración
imposible, CRC-8 mal en la ROM o en el scratchpad del DS18B20,
búsqueda en la que nadie contesta y byte cortado por un reinicio.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

# Tiempos de AN126 (velocidad estándar), en segundos
A, B, C, D, E, F = 6e-6, 64e-6, 60e-6, 10e-6, 9e-6, 55e-6
G, H, I, J = 0.0, 480e-6, 71e-6, 410e-6

# Órdenes de ROM y de función (hoja de datos del DS18B20)
ROM_ORDENES = {0x33: "leer ROM", 0x55: "elegir ROM", 0xCC: "saltar ROM",
               0xF0: "buscar ROM", 0xEC: "buscar alarma"}
FUNCIONES = {0x44: "convertir T", 0xBE: "leer scratchpad",
             0x4E: "escribir scratchpad", 0x48: "copiar scratchpad",
             0xB8: "recuperar E2", 0xB4: "leer alimentación"}


# ------------------------------------------------------------ CRC-8

def crc8(datos: bytes) -> int:
    """CRC-8 de Dallas/Maxim: x⁸ + x⁵ + x⁴ + 1, valor inicial 0.

    Se calcula bit a bit, del menos significativo al más, igual
    que el registro de desplazamiento de la hoja de datos: el
    polinomio invertido es 0x8C. Si se añade el CRC al final de
    los datos, el CRC del conjunto vale 0.
    """
    crc = 0
    for byte in datos:
        for _ in range(8):
            mezcla = (crc ^ byte) & 1
            crc >>= 1
            if mezcla:
                crc ^= 0x8C
            byte >>= 1
    return crc


def rom_valida(rom: bytes) -> bool:
    """Una ROM de 8 bytes: familia, 6 de serie y CRC de los 7."""
    return len(rom) == 8 and crc8(rom[:7]) == rom[7]


def hacer_rom(familia: int, serie: int) -> bytes:
    """ROM de 64 bits con su CRC (para pruebas y figuras)."""
    r = bytes([familia]) + serie.to_bytes(6, "little")
    return r + bytes([crc8(r)])


def temperatura_ds18b20(scratch: bytes) -> float:
    """Bytes 0 y 1 del scratchpad: entero con signo en 1/16 °C."""
    bruto = int.from_bytes(scratch[:2], "little", signed=True)
    return bruto / 16.0


# ------------------------------------------------- búsqueda de ROM

def _bits(rom: bytes) -> list[int]:
    return [(rom[k // 8] >> (k % 8)) & 1 for k in range(64)]


def buscar_roms(roms: list[bytes]) -> tuple[list[bytes], list[list]]:
    """Algoritmo de búsqueda de ROM (orden 0xF0) contra un bus
    simulado con varios esclavos.

    En cada bit, los esclavos que siguen activos envían su bit y
    luego el complemento; como el bus es un AND cableado:
      (0, 1) todos tienen 0;  (1, 0) todos tienen 1;
      (0, 0) hay de los dos: discrepancia;  (1, 1) nadie.
    El maestro elige un sentido y lo escribe; los esclavos con el
    otro bit se retiran hasta el siguiente reinicio.

    Devuelve las ROM encontradas y, por pasada, la lista de
    tripletes (bit, complemento, sentido) que se vieron en el bus.
    """
    encontradas: list[bytes] = []
    pasadas: list[list] = []
    ultima_discrepancia = -1
    anterior = [0] * 64
    if not roms:
        return [], []
    while True:
        activos = [_bits(r) for r in roms]
        elegidos: list[int] = []
        tripletes = []
        discrepancia = -1
        for k in range(64):
            bit = min(b[k] for b in activos)            # AND de bits
            comp = min(1 - b[k] for b in activos)       # AND de compl.
            if bit == 1 and comp == 1:
                tripletes.append((1, 1, None))
                pasadas.append(tripletes)
                return encontradas, pasadas
            if bit != comp:
                sentido = bit
            else:                                       # discrepancia
                if k < ultima_discrepancia:
                    sentido = anterior[k]
                else:
                    sentido = 1 if k == ultima_discrepancia else 0
                if sentido == 0:
                    discrepancia = k
            tripletes.append((bit, comp, sentido))
            elegidos.append(sentido)
            activos = [b for b in activos if b[k] == sentido]
        pasadas.append(tripletes)
        rom = bytes(sum(elegidos[8 * j + i] << i for i in range(8))
                    for j in range(8))
        encontradas.append(rom)
        anterior = elegidos
        ultima_discrepancia = discrepancia
        if ultima_discrepancia < 0:
            return encontradas, pasadas


# -------------------------------------------------------- generador

def senal_onewire(operaciones: list[tuple], fs: float = 2e6, *,
                  jitter: float = 0.0, presencia: bool = True,
                  retencion: float = 30e-6, semilla: int = 0,
                  canal: str = "DQ") -> Traza:
    """Traza DQ de una lista de operaciones:

      ("reset",)           reinicio; hay presencia si `presencia`
      ("w", bytes)         el maestro escribe esos bytes
      ("r", bytes)         el esclavo devuelve esos bytes
      ("wbit", b) / ("rbit", b)   un solo bit
      ("fuerte", t)        pull-up fuerte durante t s (parásita)

    retencion: cuánto tiempo, desde el inicio de la ranura, mantiene
               el esclavo la línea a 0 cuando lee un 0 (15-60 µs).
    """
    cr = Cronograma({canal: 1})
    cr.espera(20e-6)

    def ranura(bajo: float, total: float) -> None:
        cr.pon(canal, 0)
        cr.espera(bajo)
        cr.pon(canal, 1)
        cr.espera(total - bajo)

    def wbit(b: int) -> None:
        if b:
            ranura(A, A + B)
        else:
            ranura(C, C + D)

    def rbit(b: int) -> None:
        # el maestro baja A; si el esclavo envía 0, la retiene
        ranura(A if b else retencion, A + E + F)

    for op in operaciones:
        if op[0] == "reset":
            cr.espera(G)
            cr.pon(canal, 0)
            cr.espera(H)
            cr.pon(canal, 1)
            if presencia:
                cr.espera(30e-6)            # el esclavo espera 15-60
                cr.pon(canal, 0)
                cr.espera(120e-6)           # presencia: 60-240 µs
                cr.pon(canal, 1)
                cr.espera(I + J - 150e-6)
            else:
                cr.espera(I + J)
        elif op[0] in ("w", "r"):
            for byte in op[1]:
                for k in range(8):
                    (wbit if op[0] == "w" else rbit)((byte >> k) & 1)
        elif op[0] == "wbit":
            wbit(op[1])
        elif op[0] == "rbit":
            rbit(op[1])
        elif op[0] == "fuerte":
            cr.espera(op[1])               # DQ a 1, sin ranuras
        else:
            raise ValueError(f"operación 1-Wire desconocida: {op[0]}")
    cr.espera(100e-6)
    return cr.traza(fs, jitter=jitter, semilla=semilla)


def operaciones_busqueda(roms: list[bytes]) -> list[tuple]:
    """Operaciones de una búsqueda completa (para senal_onewire)."""
    _, pasadas = buscar_roms(roms)
    ops: list[tuple] = []
    for tripletes in pasadas:
        ops += [("reset",), ("w", b"\xF0")]
        for bit, comp, sentido in tripletes:
            ops += [("rbit", bit), ("rbit", comp)]
            if sentido is None:
                break
            ops.append(("wbit", sentido))
    return ops


# ---------------------------------------------------- decodificador

class DecodificadorOneWire(Decodificador):
    """1-Wire de velocidad estándar, con la capa de ROM del DS18B20."""

    nombre = "onewire"

    def __init__(self, canal: str = "DQ", umbral_reset: float = 400e-6,
                 umbral_cero: float = 15e-6) -> None:
        self.canal = canal
        self.canales = (canal,)
        self.umbral_reset = umbral_reset
        self.umbral_cero = umbral_cero

    def pulsos(self, traza: Traza) -> list[tuple[float, float]]:
        """Pulsos bajos: lista de (inicio, duración) en segundos."""
        s = traza.canales[self.canal]
        out, i0 = [], None
        for i in range(1, len(s)):
            if s[i - 1] == 1 and s[i] == 0:
                i0 = i
            elif s[i - 1] == 0 and s[i] == 1 and i0 is not None:
                out.append((traza.t(i0), (i - i0) / traza.fs))
                i0 = None
        if i0 is not None:
            out.append((traza.t(i0), float("inf")))
        return out

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        ev: list[Evento] = []
        tramos: list[list[tuple[float, int]]] = []
        pulsos = self.pulsos(traza)
        k = 0
        while k < len(pulsos):
            t, ancho = pulsos[k]
            if ancho == float("inf"):
                ev.append(Evento(t, traza.duracion, "bus-a-0",
                                 error="DQ se queda a 0 (¿falta la "
                                       "pull-up o hay un corto?)"))
                break
            if ancho >= self.umbral_reset:
                fin = t + ancho
                ev.append(Evento(t, fin, "reset",
                                 extra={"us": round(ancho * 1e6)}))
                sig = pulsos[k + 1] if k + 1 < len(pulsos) else None
                if sig and 15e-6 <= sig[0] - fin <= 60e-6 \
                        and 60e-6 <= sig[1] <= 240e-6:
                    ev.append(Evento(sig[0], sig[0] + sig[1],
                                     "presencia"))
                    k += 1
                else:
                    ev.append(Evento(fin, fin, "presencia", error=
                                     "nadie responde al reinicio"))
                tramos.append([])
                k += 1
                continue
            if ancho > 120e-6:
                us = ancho * 1e6
                ev.append(Evento(t, t + ancho, "pulso", error=(
                    f"pulso bajo de {us:.0f} µs: "
                    "ni ranura ni reinicio")))
                k += 1
                continue
            if not tramos:
                tramos.append([])
            tramos[-1].append((t, 0 if ancho > self.umbral_cero else 1))
            k += 1
        # cada tramo (de un reinicio al siguiente) se interpreta
        for bits in tramos:
            ev += self._interpretar(bits)
        ev.sort(key=lambda e: e.inicio)
        return ev

    def _interpretar(self, bits: list[tuple]) -> list[Evento]:
        ev: list[Evento] = []
        pos = 0

        def byte() -> Evento | None:
            nonlocal pos
            if pos + 8 > len(bits):
                if pos < len(bits):
                    ev.append(Evento(bits[pos][0], bits[-1][0], "dato",
                                     error=f"byte cortado: "
                                           f"{len(bits) - pos} bits"))
                    pos = len(bits)
                return None
            v = sum(bits[pos + i][1] << i for i in range(8))
            e = Evento(bits[pos][0], bits[pos + 7][0], "dato", v)
            pos += 8
            return e

        orden = byte()
        if orden is None:
            return ev
        orden.tipo = "rom-orden"
        orden.extra["nombre"] = ROM_ORDENES.get(orden.valor, "?")
        ev.append(orden)
        if orden.valor in (0xF0, 0xEC):
            t0 = bits[pos][0] if pos < len(bits) else orden.fin
            rom_bits = []
            while len(rom_bits) < 64 and pos + 2 <= len(bits):
                b, c = bits[pos][1], bits[pos + 1][1]
                if b == 1 and c == 1:
                    ev.append(Evento(t0, bits[pos + 1][0], "rom",
                                     error="búsqueda: nadie contesta"))
                    return ev
                if pos + 3 > len(bits):
                    break
                rom_bits.append(bits[pos + 2][1])
                pos += 3
            if len(rom_bits) == 64:
                rom = bytes(sum(rom_bits[8 * j + i] << i
                                for i in range(8)) for j in range(8))
                ev.append(self._evento_rom(rom, t0, bits[pos - 1][0]))
            return ev
        if orden.valor in (0x33, 0x55):
            datos = [byte() for _ in range(8)]
            if any(d is None for d in datos):
                return ev
            rom = bytes(d.valor for d in datos)
            ev.append(self._evento_rom(rom, datos[0].inicio,
                                       datos[-1].fin))
        if orden.valor not in ROM_ORDENES:
            orden.error = (f"orden de ROM desconocida "
                           f"0x{orden.valor:02X}")
            return ev
        func = byte()
        if func is None:
            return ev
        func.tipo = "funcion"
        func.extra["nombre"] = FUNCIONES.get(func.valor, "?")
        ev.append(func)
        datos = []
        while True:
            d = byte()
            if d is None:
                break
            datos.append(d)
        ev += datos
        if func.valor == 0xBE and len(datos) >= 9:
            sp = bytes(d.valor for d in datos[:9])
            e = Evento(datos[0].inicio, datos[8].fin, "scratchpad",
                       extra={"bytes": sp})
            if crc8(sp[:8]) != sp[8]:
                e.error = (f"CRC del scratchpad mal: llega "
                           f"0x{sp[8]:02X}, se calcula "
                           f"0x{crc8(sp[:8]):02X}")
            else:
                e.extra["celsius"] = temperatura_ds18b20(sp)
            ev.append(e)
        return ev

    @staticmethod
    def _evento_rom(rom: bytes, t0: float, t1: float) -> Evento:
        e = Evento(t0, t1, "rom", rom[0],
                   extra={"rom": rom, "texto": rom.hex(" ").upper()})
        if not rom_valida(rom):
            e.error = (f"CRC de la ROM mal: llega 0x{rom[7]:02X}, "
                       f"se calcula 0x{crc8(rom[:7]):02X}")
        return e
