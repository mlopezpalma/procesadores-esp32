"""Decodificador Modbus RTU (capítulo «Modbus RTU sobre RS-485»).

Modbus RTU viaja por una UART (normalmente 8 bits, paridad par y 1
bit de parada: 11 bits por carácter). No hay byte de inicio ni de fin:
una trama empieza tras un silencio de al menos 3,5 caracteres y sus
bytes no pueden separarse más de 1,5 caracteres (MODBUS over Serial
Line V1.02, apartado 2.5.1.1). Por encima de 19 200 baudios la norma
fija esos silencios en 750 µs y 1,750 ms.

Este módulo tiene tres capas, que se pueden usar por separado:
  1. crc16_modbus() y anadir_crc(): el CRC-16/MODBUS bit a bit.
  2. analizar_adu() y describir_pdu(): de los bytes de una trama a
     sus campos (dirección, función, registros, excepción, CRC).
  3. DecodificadorModbusRTU: de una traza de analizador lógico a
     tramas, usando el decodificador UART y los silencios.

senal_modbus_rtu() genera la traza de varias tramas para probar sin
placa, con huecos dentro de la trama si se quiere provocar un fallo.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza
from .senal import Cronograma, bits_uart
from .uart import DecodificadorUART

# Códigos de función (Modbus Application Protocol V1.1b3, apartado 6)
FUNCIONES = {
    0x01: "Read Coils",
    0x02: "Read Discrete Inputs",
    0x03: "Read Holding Registers",
    0x04: "Read Input Registers",
    0x05: "Write Single Coil",
    0x06: "Write Single Register",
    0x0F: "Write Multiple Coils",
    0x10: "Write Multiple Registers",
    0x17: "Read/Write Multiple Registers",
}

# Códigos de excepción (mismo documento, apartado 7)
EXCEPCIONES = {
    0x01: "ILLEGAL FUNCTION",
    0x02: "ILLEGAL DATA ADDRESS",
    0x03: "ILLEGAL DATA VALUE",
    0x04: "SERVER DEVICE FAILURE",
    0x05: "ACKNOWLEDGE",
    0x06: "SERVER DEVICE BUSY",
    0x08: "MEMORY PARITY ERROR",
    0x0A: "GATEWAY PATH UNAVAILABLE",
    0x0B: "GATEWAY TARGET DEVICE FAILED TO RESPOND",
}


# ------------------------------------------------------------ 1. CRC

def crc16_modbus(datos: bytes, crc: int = 0xFFFF) -> int:
    """CRC-16/MODBUS bit a bit: polinomio 0x8005 reflejado (0xA001),
    valor inicial 0xFFFF y sin XOR final."""
    for byte in datos:
        crc ^= byte
        for _ in range(8):
            if crc & 1:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc


def anadir_crc(datos: bytes) -> bytes:
    """Trama RTU completa: el CRC va al final, byte bajo primero."""
    c = crc16_modbus(datos)
    return bytes(datos) + bytes((c & 0xFF, c >> 8))


def crc_correcto(adu: bytes) -> bool:
    """El CRC de una trama recibida: el de toda la trama da 0."""
    return len(adu) >= 4 and crc16_modbus(adu) == 0


def trama_rtu(direccion: int, pdu: bytes) -> bytes:
    """Dirección + PDU + CRC."""
    if not 0 <= direccion <= 247:
        raise ValueError("dirección RTU: 0 (difusión) o 1-247")
    return anadir_crc(bytes([direccion]) + bytes(pdu))


# --------------------------------------------------------- tiempos

def tiempos_rtu(baudios: float, bits_caracter: int = 11
                ) -> tuple[float, float, float]:
    """(t_carácter, t1,5, t3,5) en segundos. Por encima de 19 200
    baudios, t1,5 = 750 µs y t3,5 = 1,750 ms (valores fijos)."""
    tc = bits_caracter / baudios
    if baudios > 19200:
        return tc, 750e-6, 1750e-6
    return tc, 1.5 * tc, 3.5 * tc


# -------------------------------------------- 2. campos de la PDU

def _u16(b: bytes, i: int) -> int:
    return (b[i] << 8) | b[i + 1]


def _bits(datos: bytes, n: int) -> list[int]:
    """Bits empaquetados: el primero en el bit 0 del primer byte."""
    return [(datos[k // 8] >> (k % 8)) & 1 for k in range(n)]


def describir_pdu(pdu: bytes, respuesta: bool | None = None) -> dict:
    """Campos de una PDU. `respuesta` None: se deduce por la forma
    (una respuesta de lectura lleva un contador de bytes que cuadra).
    Devuelve un dict con 'funcion', 'nombre', 'respuesta' y los campos
    propios, o con 'error' si la PDU no tiene la forma esperada."""
    if not pdu:
        return {"error": "PDU vacía"}
    fc = pdu[0]
    d: dict = {"funcion": fc & 0x7F,
               "nombre": FUNCIONES.get(fc & 0x7F, "desconocida")}
    if fc & 0x80:                          # respuesta de excepción
        d["respuesta"] = True
        d["excepcion"] = pdu[1] if len(pdu) > 1 else None
        d["texto"] = EXCEPCIONES.get(d["excepcion"], "desconocida")
        if len(pdu) != 2:
            d["error"] = "longitud de excepción distinta de 2"
        return d
    n = len(pdu)
    cuenta_ok = n >= 2 and pdu[1] == n - 2
    if fc in (0x01, 0x02, 0x03, 0x04):
        if respuesta is None:
            respuesta = cuenta_ok and not (n == 5 and pdu[1] == 0)
        d["respuesta"] = respuesta
        if respuesta:
            if not cuenta_ok:
                d["error"] = "contador de bytes que no cuadra"
                return d
            datos = pdu[2:]
            if fc in (0x03, 0x04):
                if len(datos) % 2:
                    d["error"] = "número impar de bytes de registros"
                    return d
                d["registros"] = [_u16(datos, i)
                                  for i in range(0, len(datos), 2)]
            else:
                d["bytes"] = list(datos)
                d["bits"] = _bits(datos, 8 * len(datos))
        else:
            if n != 5:
                d["error"] = "una petición de lectura mide 5 bytes"
                return d
            d["direccion"], d["cantidad"] = _u16(pdu, 1), _u16(pdu, 3)
            limite = 2000 if fc in (0x01, 0x02) else 125
            if not 1 <= d["cantidad"] <= limite:
                d["error"] = f"cantidad fuera de 1-{limite}"
    elif fc in (0x05, 0x06):               # la respuesta es un eco
        d["respuesta"] = respuesta
        if n != 5:
            d["error"] = "la PDU mide 5 bytes"
            return d
        d["direccion"], d["valor"] = _u16(pdu, 1), _u16(pdu, 3)
        if fc == 0x05 and d["valor"] not in (0x0000, 0xFF00):
            d["error"] = "una bobina solo admite 0xFF00 o 0x0000"
    elif fc in (0x0F, 0x10):
        if respuesta is None:
            respuesta = n == 5
        d["respuesta"] = respuesta
        if n < 5:
            d["error"] = "PDU corta"
            return d
        d["direccion"], d["cantidad"] = _u16(pdu, 1), _u16(pdu, 3)
        if not respuesta:
            nb = pdu[5] if n > 5 else -1
            if nb != n - 6:
                d["error"] = "contador de bytes que no cuadra"
                return d
            datos = pdu[6:]
            if fc == 0x10:
                d["valores"] = [_u16(datos, i)
                                for i in range(0, len(datos), 2)]
            else:
                d["bits"] = _bits(datos, d["cantidad"])
    elif fc == 0x17:
        if respuesta is None:
            respuesta = cuenta_ok
        d["respuesta"] = respuesta
        if respuesta:
            d["registros"] = [_u16(pdu, i) for i in range(2, n, 2)]
        else:
            d["lectura"] = (_u16(pdu, 1), _u16(pdu, 3))
            d["escritura"] = (_u16(pdu, 5), _u16(pdu, 7))
            d["valores"] = [_u16(pdu, i) for i in range(10, n, 2)]
    else:
        d["respuesta"] = respuesta
        d["datos"] = list(pdu[1:])
    return d


def analizar_adu(adu: bytes, respuesta: bool | None = None) -> dict:
    """Trama RTU completa (dirección + PDU + CRC) → campos."""
    if len(adu) < 4:
        return {"error": f"trama de {len(adu)} bytes (mínimo 4)",
                "crc_ok": False}
    d = describir_pdu(adu[1:-2], respuesta)
    d["esclavo"] = adu[0]
    d["crc"] = adu[-2] | (adu[-1] << 8)
    d["crc_ok"] = crc_correcto(adu)
    if not d["crc_ok"]:
        d["error"] = "CRC incorrecto"
    if len(adu) > 256:
        d["error"] = "trama de más de 256 bytes"
    return d


# ------------------------------------- 3. de la traza a las tramas

def agrupar(bytes_t: list[tuple[float, float, int]], baudios: float,
            bits_caracter: int = 11) -> list[dict]:
    """Agrupa bytes (inicio, fin, valor) en tramas por los silencios.
    Un hueco ≥ t3,5 cierra la trama; un hueco entre t1,5 y t3,5 es un
    fallo de la norma (la trama se marca, no se corta)."""
    _, t15, t35 = tiempos_rtu(baudios, bits_caracter)
    tramas: list[dict] = []
    actual: dict | None = None
    for ini, fin, v in bytes_t:
        if actual is not None:
            hueco = ini - actual["fin"]
            if hueco >= t35 * 0.999:
                tramas.append(actual)
                actual = None
            elif hueco > t15 * 1.001:
                actual["huecos"].append(hueco)
        if actual is None:
            actual = {"inicio": ini, "fin": fin, "bytes": bytearray(),
                      "huecos": []}
        actual["bytes"].append(v)
        actual["fin"] = fin
    if actual is not None:
        tramas.append(actual)
    return tramas


class DecodificadorModbusRTU(Decodificador):
    """Tramas Modbus RTU sobre la salida de un receptor RS-485 (RO)
    o sobre el TX de la UART. Las peticiones y las respuestas se
    distinguen por su forma; si no se puede, se alterna, empezando
    por una petición. Las de difusión (dirección 0) no tienen
    respuesta."""

    nombre = "modbus"

    def __init__(self, baudios: float, *, paridad: str | None = "par",
                 parada: int = 1, canal: str = "RO") -> None:
        self.baudios = baudios
        self.paridad = paridad
        self.parada = parada
        self.canal = canal
        self.canales = (canal,)
        self.bits = 1 + 8 + (1 if paridad else 0) + parada

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        uart = DecodificadorUART(self.baudios, paridad=self.paridad,
                                 parada=self.parada, canal=self.canal)
        eventos: list[Evento] = []
        bytes_t = []
        for e in uart.decodificar(traza):
            if e.error:
                eventos.append(e)          # paridad, trama, glitch...
            if e.tipo == "dato" and e.valor is not None:
                bytes_t.append((e.inicio, e.fin, e.valor))
        toca_respuesta = False
        for t in agrupar(bytes_t, self.baudios, self.bits):
            adu = bytes(t["bytes"])
            pista = toca_respuesta
            d = analizar_adu(adu)
            if "error" in d and d.get("crc_ok"):
                d = analizar_adu(adu, pista)
            if d.get("crc_ok") and d.get("respuesta") is None:
                d = analizar_adu(adu, pista)
            error = d.get("error")
            if t["huecos"]:
                h = max(t["huecos"]) * 1e6
                error = (error + "; " if error else "") + \
                    f"hueco de {h:.0f} µs dentro de la trama (> t1,5)"
            d["adu"] = adu.hex(" ").upper()
            eventos.append(Evento(t["inicio"], t["fin"], "trama",
                                  d.get("esclavo"), error, d))
            if d.get("crc_ok"):
                es_resp = bool(d.get("respuesta"))
                toca_respuesta = (not es_resp) and d.get("esclavo") != 0
        eventos.sort(key=lambda e: e.inicio)
        return eventos


def texto_trama(e: Evento) -> str:
    """Una línea legible con los campos de una trama decodificada."""
    d = e.extra
    if "funcion" not in d:
        return f"{e.inicio * 1e3:9.3f} ms  {d.get('adu', '')}  " \
               f"¡{e.error}!"
    sentido = "resp" if d.get("respuesta") else "pet "
    campos = {k: v for k, v in d.items() if k in (
        "direccion", "cantidad", "valor", "registros", "valores",
        "bits", "excepcion", "texto")}
    if "bits" in campos and "cantidad" not in d:
        campos.pop("bits")
    err = f"  ¡{e.error}!" if e.error else ""
    return (f"{e.inicio * 1e3:9.3f} ms  {sentido} esclavo {d['esclavo']:3d}"
            f"  FC {d['funcion']:02X} {d['nombre']}  {campos}{err}")


# --------------------------------------------- generador de señal

def senal_modbus_rtu(tramas: list[bytes], baudios: float, fs: float, *,
                     paridad: str | None = "par", parada: int = 1,
                     silencio: float | None = None,
                     huecos: dict[tuple[int, int], float] | None = None,
                     canal: str = "RO") -> Traza:
    """Traza de varias tramas separadas por `silencio` segundos (por
    defecto, 1,2 × t3,5). `huecos` {(trama, byte): caracteres} mete un
    silencio antes de ese byte para provocar el fallo t1,5."""
    bits_car = 1 + 8 + (1 if paridad else 0) + parada
    tc, _, t35 = tiempos_rtu(baudios, bits_car)
    sil = 1.2 * t35 if silencio is None else silencio
    huecos = huecos or {}
    tb = 1.0 / baudios
    cr = Cronograma({canal: 1})
    cr.espera(sil)
    for i, tr in enumerate(tramas):
        for k, byte in enumerate(tr):
            if (i, k) in huecos:
                cr.espera(huecos[(i, k)] * tc)
            for b in bits_uart(byte, 8, paridad, parada, False, False):
                cr.pon(canal, b)
                cr.espera(tb)
            cr.pon(canal, 1)
        cr.espera(sil)
    return cr.traza(fs)
