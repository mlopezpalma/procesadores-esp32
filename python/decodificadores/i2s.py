"""I2S: generador de trazas, decodificador y PDM a PCM.

Tres líneas: BCLK (reloj de bit), WS (selección de palabra, también
LRCLK o FS) y SD (datos). El emisor cambia SD en la bajada de BCLK
y el receptor lo lee en la subida. Las muestras van en complemento
a dos, con el bit más significativo (MSB) primero y alineadas a la
izquierda de su ranura (los bits que sobran valen 0).

Formatos (los mismos nombres que ESP-IDF, driver i2s_std):
  philips  WS = 0 izquierdo, 1 derecho; WS cambia un BCLK antes
           del MSB (el MSB va «retrasado» un bit)
  msb      igual, pero el MSB sale en el mismo BCLK en que cambia WS
           (alineado a la izquierda, left-justified)
  pcm      WS es un pulso de un BCLK al principio de la trama y el
           MSB de la primera ranura sale en el BCLK siguiente; las
           ranuras van seguidas (PCM de trama corta; con más de dos
           ranuras es TDM)

Errores que señala: ranura con un número de relojes distinto del
esperado y trama incompleta al final de la captura.

El final del archivo convierte PDM (un bit por reloj, densidad de
unos proporcional a la señal) en PCM con un filtro CIC.
"""
from __future__ import annotations

import math
import random

from .base import Decodificador, Evento, Traza
from .senal import Cronograma

FORMATOS = ("philips", "msb", "pcm")


def _a_bits(v: int, bits: int, ancho: int) -> list[int]:
    """Muestra con signo -> bits de la ranura, MSB primero."""
    v &= (1 << bits) - 1
    return [(v >> k) & 1 for k in range(bits - 1, -1, -1)] \
        + [0] * (ancho - bits)


def _con_signo(v: int, bits: int) -> int:
    return v - (1 << bits) if v & (1 << (bits - 1)) else v


def senal_i2s(canales: list[list[int]], bits: int, fs_audio: float,
              fs: float, *, formato: str = "philips",
              ancho_ranura: int | None = None, jitter: float = 0.0,
              relojes_de_menos: int | None = None,
              semilla: int = 0) -> Traza:
    """Traza BCLK/WS/SD.

    canales:          una lista de muestras por ranura (2 = estéreo;
                      más de 2 solo con formato 'pcm', es decir, TDM).
    bits:             bits útiles por muestra (16, 24 o 32).
    ancho_ranura:     relojes por ranura (por defecto, `bits`).
    relojes_de_menos: índice de trama a la que se le quita un BCLK
                      de su última ranura (fallo inyectado).
    """
    if formato not in FORMATOS:
        raise ValueError(f"formato: {FORMATOS}")
    ancho = ancho_ranura or bits
    n_ran = len(canales)
    if formato != "pcm" and n_ran != 2:
        raise ValueError("philips y msb son de dos ranuras")
    tb = 1.0 / (fs_audio * n_ran * ancho)       # periodo de BCLK
    cr = Cronograma({"BCLK": 0, "WS": 1 if formato != "pcm" else 0,
                     "SD": 0})
    cr.espera(2 * tb)
    # la secuencia de (ws, sd) de cada reloj, trama a trama
    seq: list[tuple[int, int]] = []
    n_tramas = len(canales[0])
    for k in range(n_tramas):
        trama: list[tuple[int, int]] = []
        for r in range(n_ran):
            b = _a_bits(canales[r][k], bits, ancho)
            if formato == "pcm":
                ws = [1 if (r == 0 and i == 0) else 0
                      for i in range(ancho)]
            else:
                ws = [r] * ancho
            trama += list(zip(ws, b))
        if relojes_de_menos == k:
            trama.pop()
        seq += trama
    # philips y pcm: los datos van un reloj por detrás de WS
    if formato in ("philips", "pcm"):
        ws_l = [w for w, _ in seq] + [seq[0][0] if formato != "pcm"
                                       else 0]
        sd_l = [0] + [d for _, d in seq]
        seq = list(zip(ws_l, sd_l))
    for ws, sd in seq:
        cr.pon("BCLK", 0)                     # bajada: cambian WS y SD
        cr.pon("WS", ws)
        cr.pon("SD", sd)
        cr.espera(tb / 2)
        cr.pon("BCLK", 1)                     # subida: se leen
        cr.espera(tb / 2)
    cr.pon("BCLK", 0)
    cr.espera(2 * tb)
    return cr.traza(fs, jitter=jitter, semilla=semilla)


class DecodificadorI2S(Decodificador):
    """I2S estándar (Philips, MSB) y PCM/TDM de trama corta."""

    nombre = "i2s"
    canales = ("BCLK", "WS", "SD")

    def __init__(self, formato: str = "philips", bits: int = 16, *,
                 ancho_ranura: int | None = None,
                 ranuras: int = 2) -> None:
        if formato not in FORMATOS:
            raise ValueError(f"formato: {FORMATOS}")
        self.formato = formato
        self.bits = bits
        self.ancho = ancho_ranura or bits
        self.ranuras = ranuras

    def decodificar(self, traza: Traza) -> list[Evento]:
        self.comprobar_canales(traza)
        bclk = traza.canales["BCLK"]
        ws, sd = traza.canales["WS"], traza.canales["SD"]
        subidas = [i for i in range(1, len(bclk))
                   if bclk[i - 1] == 0 and bclk[i] == 1]
        w = [ws[i] for i in subidas]
        d = [sd[i] for i in subidas]
        # comienzos de palabra (índices en la lista de subidas)
        if self.formato == "pcm":
            inicios = [k + 1 for k in range(len(w))
                       if w[k] == 1 and (k == 0 or w[k - 1] == 0)]
            paso = self.ancho * self.ranuras
        else:
            # antes de la captura WS estaba en reposo (a 1): si empieza
            # a 0, el primer reloj ya es un cambio
            cambios = ([0] if w and w[0] == 0 else []) + \
                [k for k in range(1, len(w)) if w[k] != w[k - 1]]
            desfase = 1 if self.formato == "philips" else 0
            inicios = [k + desfase for k in cambios]
            paso = self.ancho
        ev: list[Evento] = []
        for n, k0 in enumerate(inicios):
            sig = inicios[n + 1] if n + 1 < len(inicios) else None
            disponible = (sig if sig is not None else len(d)) - k0
            t0 = traza.t(subidas[k0]) if k0 < len(subidas) else \
                traza.duracion
            if sig is not None and disponible != paso:
                t1 = traza.t(subidas[sig - 1])
                ev.append(Evento(t0, t1, "ranura", error=(
                    f"ranura de {disponible} relojes; "
                    f"se esperaban {paso}")))
                continue
            if self.formato == "pcm":
                slots = [(r, k0 + r * self.ancho)
                         for r in range(self.ranuras)]
            else:
                canal = w[k0] if k0 < len(w) else 0
                slots = [(canal, k0)]
            for canal, ki in slots:
                if ki + self.bits > len(d):
                    if sig is None and ki < len(d) - 1:
                        ev.append(Evento(t0, traza.duracion, "muestra",
                                         error="trama incompleta"))
                    break
                v = int("".join(map(str, d[ki:ki + self.bits])), 2)
                ev.append(Evento(traza.t(subidas[ki]),
                                 traza.t(subidas[ki + self.bits - 1]),
                                 "muestra", _con_signo(v, self.bits),
                                 extra={"canal": canal}))
        return ev


def muestras_de(eventos: list[Evento], canal: int) -> list[int]:
    """Las muestras correctas de una ranura (0 = izquierda)."""
    return [e.valor for e in eventos if e.tipo == "muestra"
            and not e.error and e.extra.get("canal") == canal]


# --------------------------------------------------- PDM y filtro CIC

def modulador_pdm(x: list[float]) -> list[int]:
    """Modulador sigma-delta de segundo orden: muestras en [-1, 1]
    a bits 0/1 (1 = +1, 0 = -1). Es lo que hace por dentro un
    micrófono PDM con la señal de su membrana."""
    i1 = i2 = 0.0
    y = 0.0
    out = []
    for v in x:
        i1 += v - y
        i2 += i1 - y
        b = 1 if i2 >= 0 else 0
        y = 1.0 if b else -1.0
        out.append(b)
    return out


def cic_decimar(bits: list[int], r: int, n: int = 4) -> list[float]:
    """Filtro CIC de orden n que diezma por r: PDM -> PCM.

    n integradores a la frecuencia de PDM, se toma una de cada r
    muestras y n peines (resta con la muestra anterior) a la
    frecuencia de salida. Solo suma y resta enteros, por eso cabe
    en un microcontrolador. Ganancia en continua: rⁿ. La salida va
    normalizada a [-1, 1] y sin la componente continua del ±1.
    """
    integ = [0] * n
    peine = [0] * n
    out: list[float] = []
    for k, b in enumerate(bits):
        v = 1 if b else -1
        for j in range(n):
            integ[j] += v
            v = integ[j]
        if (k + 1) % r == 0:
            for j in range(n):
                v, peine[j] = v - peine[j], v
            out.append(v / r ** n)
    return out[n:]                        # se quita el arranque


def senoidal(f: float, fs: float, n: int, amplitud: float = 0.5,
             ruido: float = 0.0, semilla: int = 0) -> list[float]:
    """n muestras de un seno de frecuencia f a fs muestras/s."""
    rng = random.Random(semilla)
    return [amplitud * math.sin(2 * math.pi * f * k / fs)
            + (rng.gauss(0, ruido) if ruido else 0.0) for k in range(n)]


def amplitud_a(x: list[float], f: float, fs: float) -> float:
    """Amplitud de la componente de frecuencia f (correlación con
    un seno y un coseno: un solo punto de la DFT)."""
    n = len(x)
    s = sum(v * math.sin(2 * math.pi * f * k / fs)
            for k, v in enumerate(x))
    c = sum(v * math.cos(2 * math.pi * f * k / fs)
            for k, v in enumerate(x))
    return 2 * math.hypot(s, c) / n


def dbfs(x: list[float]) -> float:
    """Nivel RMS en dBFS respecto a un seno de fondo de escala
    (convenio: un seno de amplitud 1 da 0 dBFS)."""
    rms = math.sqrt(sum(v * v for v in x) / len(x))
    return 20 * math.log10(rms * math.sqrt(2)) if rms else -math.inf
