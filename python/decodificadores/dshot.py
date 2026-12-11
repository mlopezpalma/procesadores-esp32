"""DShot: trama digital del controlador de vuelo al ESC (capítulo 28).

Una trama tiene 16 bits, del más significativo al menos significativo:
    11 bits de valor | 1 bit de petición de telemetría | 4 bits de CRC
  - valor 0: parar (desarmar); 1…47: órdenes; 48…2047: acelerador
    (2000 escalones);
  - CRC = (d ^ d>>4 ^ d>>8) & 0xF con d = valor<<1 | telemetría; en DShot
    bidireccional se invierte (~CRC) y la línea va invertida (reposo a 1).
Cada bit dura lo mismo (1,67 µs en DShot600) y se distingue por el tiempo
en alto: 75 % del bit para un 1 y 37,5 % para un 0. Entre tramas, la línea
queda en reposo. Así lo implementa DShotRMT 0.9.5 (dshot_definitions.h y
DShotRMT.cpp), que redondea los tiempos a ticks de 125 ns (RMT a 8 MHz).

El decodificador mide, flanco a flanco, el periodo y el tiempo en alto de
cada bit, decide 1 o 0 por la mitad entre 37,5 % y 75 % y agrupa 16 bits
separados por silencios de más de dos bits.
"""
from __future__ import annotations

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

# modo -> (duración del bit, tiempo en alto de un 1) en µs, según DShotRMT
TIEMPOS_US = {150: (6.67, 5.00), 300: (3.33, 2.50), 600: (1.67, 1.25),
              1200: (0.83, 0.67)}


def crc_dshot(dato12: int, invertido: bool = False) -> int:
    """CRC de 4 bits de los 12 bits (valor + telemetría)."""
    c = (dato12 ^ (dato12 >> 4) ^ (dato12 >> 8)) & 0xF
    return (~c) & 0xF if invertido else c


def trama(valor: int, telemetria: bool = False, bidireccional: bool = False) -> int:
    """Palabra de 16 bits de una trama DShot."""
    if not 0 <= valor <= 2047:
        raise ValueError("el valor DShot va de 0 a 2047")
    d = (valor << 1) | int(telemetria)
    return (d << 4) | crc_dshot(d, bidireccional)


def campos(palabra: int, bidireccional: bool = False) -> dict:
    """Separa una palabra de 16 bits en sus campos y comprueba el CRC."""
    d = palabra >> 4
    valor, tel, crc = d >> 1, d & 1, palabra & 0xF
    tipo = "parar" if valor == 0 else "orden" if valor < 48 else "acelerador"
    return {"valor": valor, "telemetria": tel, "crc": crc, "tipo": tipo,
            "crc_ok": crc == crc_dshot(d, bidireccional)}


def acelerador_porcentaje(pct: float) -> int:
    """Valor DShot para un porcentaje, como sendThrottlePercent de DShotRMT:
    48 + (2047 − 48)·pct/100 truncado, con la aritmética float de 32 bits
    del ESP32 (en doble precisión el 100 % daría 2046)."""
    import numpy as np
    if not 0 <= pct <= 100:
        raise ValueError("porcentaje fuera de 0…100")
    razon = np.float32(2047 - 48) / np.float32(100.0)
    return int(np.float32(48) + razon * np.float32(pct))


def tiempos(modo: int, tick_us: float | None = None) -> tuple[float, float, float]:
    """(bit, alto de un 1, alto de un 0) en µs. Con tick_us, truncados a ticks
    enteros como hace DShotRMT (bit = int(bit·8), T1H = int(1,25·8), T0H = T1H/2)."""
    bit, t1h = TIEMPOS_US[modo]
    if tick_us is None:
        return bit, t1h, t1h / 2
    ticks = round(1 / tick_us)
    nb, n1 = int(bit * ticks), int(t1h * ticks)
    return nb * tick_us, n1 * tick_us, (n1 >> 1) * tick_us


def senal_dshot(palabras: list[int], modo: int = 600, fs: float = 48e6, *,
                pausa_us: float = 20.0, invertida: bool = False,
                tick_us: float | None = None, error_reloj: float = 0.0,
                canal: str = "DSHOT", **kw) -> Traza:
    """Traza de una o varias tramas. error_reloj escala todos los tiempos
    (0,02 = el emisor va un 2 % lento). Los demás argumentos van a
    Cronograma.traza (jitter, semilla)."""
    bit, t1h, t0h = (x * 1e-6 * (1 + error_reloj) for x in tiempos(modo, tick_us))
    reposo, activo = (1, 0) if invertida else (0, 1)
    c = Cronograma({canal: reposo})
    c.espera(pausa_us * 1e-6)
    for p in palabras:
        for k in range(15, -1, -1):
            alto = t1h if (p >> k) & 1 else t0h
            c.pon(canal, activo)
            c.espera(alto)
            c.pon(canal, reposo)
            c.espera(bit - alto)
        c.espera(pausa_us * 1e-6)
    return c.traza(fs, **kw)


class DecodificadorDShot(Decodificador):
    """De la traza de la línea DShot a tramas de 16 bits."""

    nombre = "dshot"

    def __init__(self, modo: int = 600, *, canal: str = "DSHOT",
                 invertida: bool = False, bidireccional: bool = False,
                 tolerancia: float = 0.15) -> None:
        if modo not in TIEMPOS_US:
            raise ValueError(f"modo DShot desconocido: {modo}")
        self.modo = modo
        self.canal = canal
        self.canales = (canal,)
        self.invertida = invertida or bidireccional
        self.bidireccional = bidireccional
        self.tolerancia = tolerancia

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        s = traza.canales[self.canal]
        if self.invertida:
            s = [1 - v for v in s]
        bit_s = TIEMPOS_US[self.modo][0] * 1e-6
        # flancos de subida (inicio de bit) y de bajada (fin del tiempo en alto)
        subidas = [i for i in range(1, len(s)) if s[i - 1] == 0 and s[i] == 1]
        bajadas = [i for i in range(1, len(s)) if s[i - 1] == 1 and s[i] == 0]
        eventos: list[Evento] = []
        bits: list[int] = []
        ini = None
        descartar = False
        j = 0
        for n, i0 in enumerate(subidas):
            while j < len(bajadas) and bajadas[j] <= i0:
                j += 1
            if j >= len(bajadas):
                break
            alto = (bajadas[j] - i0) / traza.fs
            if ini is None:
                ini = i0
            bits.append(1 if alto > 0.5625 * bit_s else 0)
            siguiente = subidas[n + 1] if n + 1 < len(subidas) else None
            periodo = None if siguiente is None else (siguiente - i0) / traza.fs
            fin_trama = periodo is None or periodo > 2 * bit_s
            if descartar:                   # resto de una trama ya marcada
                if fin_trama:
                    descartar, bits, ini = False, [], None
                continue
            if not fin_trama and abs(periodo - bit_s) > self.tolerancia * bit_s:
                eventos.append(Evento(traza.t(ini), traza.t(siguiente), "trama",
                                      error=f"bit de {periodo * 1e6:.2f} µs "
                                            f"(esperado {bit_s * 1e6:.2f} µs)"))
                descartar = True
                continue
            if fin_trama:
                fin = traza.t(bajadas[j])
                if len(bits) != 16:
                    eventos.append(Evento(traza.t(ini), fin, "trama",
                                          error=f"trama de {len(bits)} bits"))
                else:
                    palabra = int("".join(map(str, bits)), 2)
                    cp = campos(palabra, self.bidireccional)
                    eventos.append(Evento(traza.t(ini), fin, "trama", palabra,
                                          None if cp["crc_ok"] else "CRC malo", cp))
                bits, ini = [], None
        return eventos


def valores_dshot(eventos: list[Evento]) -> list[int]:
    """Los valores (11 bits) de las tramas correctas."""
    return [e.extra["valor"] for e in eventos if e.tipo == "trama" and not e.error]
