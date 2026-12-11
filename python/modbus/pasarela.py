"""Pasarela Modbus TCP → RTU (capítulo «Modbus TCP y pasarelas»).

Es la misma lógica que el proyecto 55c (include/modbus_trama.h), escrita
en Python para probarla en el PC con las mismas tramas:

  petición TCP:  [TID 2][PID 2 = 0][LEN 2][UID 1][PDU …]
  petición RTU:  [UID 1][PDU …][CRC 2, byte bajo primero]
  respuesta RTU → se comprueba el CRC → respuesta TCP con el mismo TID.

Si el esclavo no contesta, la pasarela responde con la excepción 0x0B
(GATEWAY TARGET DEVICE FAILED TO RESPOND); si la unidad no es una
dirección RTU válida, con la 0x0A (GATEWAY PATH UNAVAILABLE), como
indica la especificación del protocolo (apartado 7).

    python -m modbus.pasarela --escucha 1502 --rtu-tcp 127.0.0.1:5021
    python -m modbus.pasarela --escucha 1502 --serie /dev/ttyUSB0
"""
from __future__ import annotations

import argparse
import asyncio
import struct

from decodificadores.modbus_rtu import anadir_crc, crc16_modbus

EXC_CAMINO = 0x0A       # GATEWAY PATH UNAVAILABLE
EXC_SIN_RESPUESTA = 0x0B  # GATEWAY TARGET DEVICE FAILED TO RESPOND


class TramaMala(ValueError):
    """Trama TCP o RTU que no cumple el formato."""


def mbap_a_rtu(adu: bytes) -> tuple[int, int, bytes]:
    """Petición Modbus TCP → (TID, unidad, trama RTU con CRC)."""
    if len(adu) < 8:
        raise TramaMala("ADU TCP de menos de 8 bytes")
    tid, pid, lon = struct.unpack(">HHH", adu[:6])
    if pid != 0:
        raise TramaMala("identificador de protocolo distinto de 0")
    if lon != len(adu) - 6:
        raise TramaMala("campo de longitud que no cuadra")
    uid = adu[6]
    return tid, uid, anadir_crc(adu[6:])


def rtu_a_mbap(tid: int, rtu: bytes) -> bytes:
    """Respuesta RTU (con CRC) → respuesta Modbus TCP con ese TID."""
    if len(rtu) < 4 or crc16_modbus(rtu) != 0:
        raise TramaMala("CRC incorrecto en la respuesta RTU")
    cuerpo = rtu[:-2]                       # unidad + PDU, sin CRC
    return struct.pack(">HHH", tid, 0, len(cuerpo)) + cuerpo


def excepcion_mbap(tid: int, uid: int, funcion: int,
                   codigo: int) -> bytes:
    """Respuesta de excepción: función | 0x80 y el código."""
    return struct.pack(">HHHBBB", tid, 0, 3, uid, funcion | 0x80,
                       codigo)


def longitud_respuesta(cabeza: bytes) -> int | None:
    """Bytes totales de una respuesta RTU a partir de sus 3 primeros
    (unidad, función y, si hace falta, contador). None: aún no se
    sabe."""
    if len(cabeza) < 2:
        return None
    fc = cabeza[1]
    if fc & 0x80:
        return 5                            # uid, fc, código, CRC
    if fc in (0x05, 0x06, 0x0F, 0x10):
        return 8                            # uid, fc, 2 + 2, CRC
    if len(cabeza) < 3:
        return None
    return 3 + cabeza[2] + 2                # uid, fc, n, datos, CRC


def respuesta_de_pasarela(adu: bytes,
                          rtu_respuesta: bytes | None) -> bytes:
    """Lo que la pasarela devuelve al cliente TCP para una petición y la
    respuesta RTU recibida (None = el esclavo no contestó a tiempo)."""
    tid, uid, _ = mbap_a_rtu(adu)
    fc = adu[7]
    if not 1 <= uid <= 247:
        return excepcion_mbap(tid, uid, fc, EXC_CAMINO)
    if rtu_respuesta is None:
        return excepcion_mbap(tid, uid, fc, EXC_SIN_RESPUESTA)
    try:
        if rtu_respuesta[0] != uid:
            raise TramaMala("respuesta de otro esclavo")
        return rtu_a_mbap(tid, rtu_respuesta)
    except (TramaMala, IndexError):
        return excepcion_mbap(tid, uid, fc, EXC_SIN_RESPUESTA)


# ------------------------------------------------ el lado RS-485

class EnlaceRtuTcp:
    """Bus RTU simulado: tramas RTU dentro de una conexión TCP (el
    esclavo_simulado con --rtu-tcp, o un conversor «RTU over TCP»)."""

    def __init__(self, host: str, puerto: int) -> None:
        self.host, self.puerto = host, puerto
        self.r = self.w = None

    async def transaccion(self, rtu: bytes,
                          plazo: float) -> bytes | None:
        if self.w is None:
            self.r, self.w = await asyncio.open_connection(self.host,
                                                          self.puerto)
        self.w.write(rtu)
        await self.w.drain()
        try:
            return await asyncio.wait_for(self._leer(), plazo)
        except asyncio.TimeoutError:
            return None
        except ConnectionError:              # el otro extremo cerró
            self.w = None
            return None

    async def _leer(self) -> bytes:
        buf = b""
        while True:
            n = longitud_respuesta(buf)
            if n is not None and len(buf) >= n:
                return buf[:n]
            trozo = await self.r.read(n - len(buf) if n else 1)
            if not trozo:
                raise ConnectionResetError("conexión cerrada")
            buf += trozo

    async def cerrar(self) -> None:
        if self.w is not None:
            self.w.close()


class EnlaceSerie:
    """Bus RS-485 real por un adaptador USB (pyserial), 8E1 por
    defecto."""

    def __init__(self, puerto: str, baudios: int,
                 paridad: str = "E") -> None:
        import serial                        # solo si se usa
        self.s = serial.Serial(puerto, baudios, bytesize=8,
                               parity=paridad,
                               stopbits=1, timeout=0)

    async def transaccion(self, rtu: bytes,
                          plazo: float) -> bytes | None:
        self.s.reset_input_buffer()
        self.s.write(rtu)
        fin = asyncio.get_running_loop().time() + plazo
        buf = b""
        while asyncio.get_running_loop().time() < fin:
            buf += self.s.read(256)
            n = longitud_respuesta(buf)
            if n is not None and len(buf) >= n:
                return buf[:n]
            await asyncio.sleep(0.002)
        return None

    async def cerrar(self) -> None:
        self.s.close()


class Pasarela:
    """Servidor Modbus TCP que reenvía cada petición al bus RTU. Las
    peticiones de todos los clientes pasan de una en una (el bus es
    semidúplex): un candado las pone en cola."""

    def __init__(self, enlace, plazo: float = 0.5,
                 giro: float = 0.15) -> None:
        self.enlace = enlace
        self.plazo = plazo
        self.giro = giro              # retardo de giro tras difundir
        self.candado = asyncio.Lock()
        self.atendidas = 0

    async def atender(self, r: asyncio.StreamReader,
                      w: asyncio.StreamWriter) -> None:
        try:
            while True:
                cab = await r.readexactly(6)
                lon = struct.unpack(">H", cab[4:6])[0]
                adu = cab + await r.readexactly(lon)
                tid, uid, rtu = mbap_a_rtu(adu)
                resp = None
                if 1 <= uid <= 247:
                    async with self.candado:
                        resp = await self.enlace.transaccion(
                            rtu, self.plazo)
                elif uid == 0:                # difusión: sin respuesta
                    async with self.candado:
                        await self.enlace.transaccion(rtu, 0.01)
                        await asyncio.sleep(self.giro)
                    continue
                w.write(respuesta_de_pasarela(adu, resp))
                await w.drain()
                self.atendidas += 1
        except (asyncio.IncompleteReadError, ConnectionResetError,
                TramaMala):
            pass
        finally:
            w.close()

    async def servir(self, anfitrion: str, puerto: int):
        return await asyncio.start_server(self.atender, anfitrion,
                                          puerto)


async def principal(a) -> None:
    if a.serie:
        enlace = EnlaceSerie(a.serie, a.baudios, a.paridad)
    else:
        h, _, p = a.rtu_tcp.partition(":")
        enlace = EnlaceRtuTcp(h, int(p))
    srv = await Pasarela(enlace, a.plazo).servir(a.anfitrion, a.escucha)
    print(f"Pasarela Modbus TCP en el puerto {a.escucha}")
    async with srv:
        await srv.serve_forever()


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description="Pasarela Modbus TCP → RTU")
    p.add_argument("--escucha", type=int, default=1502)
    p.add_argument("--anfitrion", default="127.0.0.1")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--rtu-tcp",
                   help="anfitrión:puerto del bus simulado")
    g.add_argument("--serie", help="/dev/ttyUSB0, COM5…")
    p.add_argument("--baudios", type=int, default=9600)
    p.add_argument("--paridad", choices=("N", "E", "O"), default="E")
    p.add_argument("--plazo", type=float, default=0.5, help="s")
    asyncio.run(principal(p.parse_args(argv)))


if __name__ == "__main__":
    main()
