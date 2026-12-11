"""Cola persistente con reenvío ordenado: gemela de la del 43b.

Mismo formato de archivo que proyectos/43b-cola-littlefs/src/cola.h,
para poder probar en el PC lo que hace la placa cuando se cae la red
o se va la luz a mitad de una escritura.

cola.dat  registros seguidos:
          0xA5 | seq u32 | ltema u8 | lcarga u16 | tema | carga | crc8
          (enteros en little endian, como los guarda el ESP32)
cola.ptr  seq u32 del primer registro sin confirmar + crc8

- meter() añade al final y nunca reescribe lo anterior.
- siguiente() da el registro más antiguo sin confirmar; solo hay uno
  en vuelo, así que el orden de llegada es el de medida.
- confirmar(seq) avanza el puntero cuando llega el PUBACK.
- Al abrir, un registro final cortado (CRC mal o incompleto) se
  trunca: es el que se estaba escribiendo cuando se fue la luz.
- Si se llena, se descarta el más antiguo y se cuenta.
"""
from __future__ import annotations

import os
import struct
from pathlib import Path

MAGIA = 0xA5
CABECERA = struct.Struct("<BIBH")       # magia, seq, ltema, lcarga


def crc8(datos: bytes) -> int:
    """CRC-8 con polinomio 0x07 (CRC-8/SMBUS), valor inicial 0."""
    crc = 0
    for b in datos:
        crc ^= b
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if crc & 0x80 else \
                (crc << 1) & 0xFF
    return crc


def registro(seq: int, tema: str, carga: bytes) -> bytes:
    t = tema.encode()
    cuerpo = CABECERA.pack(MAGIA, seq, len(t), len(carga)) + t + carga
    return cuerpo + bytes([crc8(cuerpo[1:])])


class ColaPersistente:
    def __init__(self, carpeta: Path, limite: int = 32 * 1024):
        self.dat = Path(carpeta) / "cola.dat"
        self.ptr = Path(carpeta) / "cola.ptr"
        self.limite = limite
        self.descartados = 0
        self.truncados = 0
        self._abrir()

    # -- lectura del disco -------------------------------------------
    def _leer_registros(self) -> list[tuple[int, int, str, bytes]]:
        """[(posición, seq, tema, carga)] hasta el primer fallo."""
        if not self.dat.exists():
            return []
        datos = self.dat.read_bytes()
        regs, pos = [], 0
        while pos + CABECERA.size <= len(datos):
            magia, seq, lt, lc = CABECERA.unpack_from(datos, pos)
            fin = pos + CABECERA.size + lt + lc + 1
            if magia != MAGIA or fin > len(datos):
                break
            cuerpo = datos[pos:fin - 1]
            if crc8(cuerpo[1:]) != datos[fin - 1]:
                break
            ini = pos + CABECERA.size
            regs.append((pos, seq, datos[ini:ini + lt].decode(),
                         datos[ini + lt:ini + lt + lc]))
            pos = fin
        if pos != len(datos):                # cola cortada: se trunca
            self.truncados += 1
            with open(self.dat, "r+b") as f:
                f.truncate(pos)
        return regs

    def _leer_ptr(self) -> int:
        try:
            b = self.ptr.read_bytes()
            if len(b) == 5 and crc8(b[:4]) == b[4]:
                return struct.unpack("<I", b[:4])[0]
        except FileNotFoundError:
            pass
        return 0

    def _escribir_ptr(self, seq: int) -> None:
        tmp = self.ptr.with_suffix(".tmp")
        b = struct.pack("<I", seq)
        tmp.write_bytes(b + bytes([crc8(b)]))
        os.replace(tmp, self.ptr)            # renombrar es atómico

    def _abrir(self) -> None:
        self.regs = self._leer_registros()
        self.primero = self._leer_ptr()
        ultimo = self.regs[-1][1] if self.regs else self.primero - 1
        self.siguiente_seq = max(ultimo + 1, self.primero)

    # -- operaciones ---------------------------------------------------
    def pendientes(self) -> list[tuple[int, str, bytes]]:
        return [(s, t, c) for _, s, t, c in self.regs
                if s >= self.primero]

    def tamano(self) -> int:
        return self.dat.stat().st_size if self.dat.exists() else 0

    def meter(self, tema: str, carga: bytes) -> int:
        r = registro(self.siguiente_seq, tema, carga)
        if len(r) > self.limite:
            raise ValueError("mensaje mayor que la cola")
        while self.tamano() + len(r) > self.limite:
            pend = self.pendientes()
            if not pend:
                self._compactar()
                break
            self.descartados += 1             # se pierde el más viejo
            self.primero = pend[0][0] + 1
            self._escribir_ptr(self.primero)
            self._compactar()
        with open(self.dat, "ab") as f:
            f.write(r)
            f.flush()
            os.fsync(f.fileno())
        pos = self.tamano() - len(r)
        self.regs.append((pos, self.siguiente_seq, tema, carga))
        self.siguiente_seq += 1
        return self.siguiente_seq - 1

    def siguiente(self) -> tuple[int, str, bytes] | None:
        pend = self.pendientes()
        return pend[0] if pend else None

    def confirmar(self, seq: int) -> None:
        pend = self.pendientes()
        if not pend or pend[0][0] != seq:
            return                         # confirmación fuera de orden
        self.primero = seq + 1
        self._escribir_ptr(self.primero)
        if len(pend) == 1:
            self.dat.unlink(missing_ok=True)   # vacía: se borra
            self.regs = []
        elif self._pos_primero() > self.limite // 2:
            self._compactar()               # la mitad ya confirmada

    def _pos_primero(self) -> int:
        for pos, s, _, _ in self.regs:
            if s >= self.primero:
                return pos
        return self.tamano()

    def _compactar(self) -> None:
        """Reescribe solo los pendientes y sustituye el archivo."""
        tmp = self.dat.with_suffix(".tmp")
        with open(tmp, "wb") as f:
            for s, t, c in self.pendientes():
                f.write(registro(s, t, c))
        os.replace(tmp, self.dat)
        self.regs = self._leer_registros()
