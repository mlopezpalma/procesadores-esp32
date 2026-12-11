"""Generador de trazas digitales para probar los decodificadores.

Convierte bytes en las señales que vería un analizador lógico:
listas de 0/1 muestreadas a una frecuencia fs. Sirve para tres
cosas: probar los decodificadores sin placa, dibujar diagramas
de tiempos y provocar fallos a propósito.

Fallos que se pueden inyectar:
  - jitter: ruido gaussiano en el instante de cada flanco (s);
  - error de baudios del transmisor UART (fracción, 0,03 = 3 %);
  - paridad mala o bit de parada a 0 en tramas UART elegidas;
  - esclavo I2C que no responde (sin ACK) o rechaza un byte;
  - flanco de subida lento en I2C (pull-up demasiado grande);
  - CS de SPI que sube antes de terminar la palabra;
  - pulsos espurios (glitches) en cualquier canal.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass

from .base import Traza


class Cronograma:
    """Apunta los cambios de nivel de varios canales en el tiempo.

    Se usa así: pon(canal, nivel) cambia un canal en el instante
    actual y espera(dt) avanza el reloj. Al final, traza() muestrea.
    """

    def __init__(self, iniciales: dict[str, int]) -> None:
        self.t = 0.0
        self.iniciales = dict(iniciales)
        self.nivel = dict(iniciales)
        self.cambios: dict[str, list[tuple[float, int]]] = {
            c: [] for c in iniciales}

    def pon(self, canal: str, nivel: int) -> None:
        if self.nivel[canal] != nivel:
            self.cambios[canal].append((self.t, nivel))
            self.nivel[canal] = nivel

    def espera(self, dt: float) -> None:
        self.t += dt

    def traza(self, fs: float, *, jitter: float = 0.0,
              subida: float = 0.0, semilla: int = 0) -> Traza:
        """Muestrea los canales a fs Hz.

        jitter: desviación típica (s) añadida a cada flanco.
        subida: retraso (s) de los flancos de subida, como el que
                produce una pull-up con mucha capacidad en el bus.
        """
        rng = random.Random(semilla)
        n = math.ceil(self.t * fs)
        canales = {}
        for c, lista in self.cambios.items():
            lista = _deformar(lista, jitter, subida, rng)
            canales[c] = muestrear(lista, self.iniciales[c], fs, n)
        return Traza(fs, canales)


def _deformar(cambios, jitter, subida, rng):
    """Aplica jitter y retraso de subida sin desordenar flancos."""
    out: list[tuple[float, int]] = []
    for t, nivel in cambios:
        t += rng.gauss(0.0, jitter) if jitter else 0.0
        t += subida if nivel == 1 else 0.0
        if out and t <= out[-1][0]:
            # el flanco llega antes que el anterior: el pulso
            # intermedio desaparece (como en la línea real)
            out.pop()
            continue
        out.append((t, nivel))
    return out


def muestrear(cambios, inicial: int, fs: float, n: int) -> list[int]:
    """Lista de n muestras a partir de [(t, nivel), ...]."""
    s = [inicial] * n
    for k, (t, nivel) in enumerate(cambios):
        i0 = max(0, math.ceil(t * fs - 1e-9))
        fin = cambios[k + 1][0] if k + 1 < len(cambios) else None
        i1 = n if fin is None else max(0, math.ceil(fin * fs - 1e-9))
        i1 = min(i1, n)
        if i0 < i1:
            s[i0:i1] = [nivel] * (i1 - i0)
    return s


def anadir_pulso(traza: Traza, canal: str, t: float, ancho: float,
                 nivel: int) -> None:
    """Fuerza `nivel` en un canal durante `ancho` s (un glitch)."""
    i0 = int(t * traza.fs)
    i1 = min(traza.n, i0 + max(1, int(ancho * traza.fs)))
    traza.canales[canal][i0:i1] = [nivel] * (i1 - i0)


# ---------------------------------------------------------------- UART

def bits_uart(byte: int, bits: int = 8, paridad: str | None = None,
              parada: int = 1, paridad_mala: bool = False,
              parada_mala: bool = False) -> list[int]:
    """Niveles lógicos de una trama: inicio, datos (LSB primero),
    paridad ('par' o 'impar') y parada."""
    datos = [(byte >> k) & 1 for k in range(bits)]
    trama = [0] + datos
    if paridad:
        p = sum(datos) % 2              # 1 si hay un n.º impar de unos
        if paridad == "impar":
            p ^= 1
        trama.append(p ^ int(paridad_mala))
    trama += [0 if parada_mala else 1] * parada
    return trama


def senal_uart(datos: bytes, baudios: float, fs: float, *,
               bits: int = 8, paridad: str | None = None,
               parada: int = 1, error_baudios: float = 0.0,
               jitter: float = 0.0, paridad_mala=(), parada_mala=(),
               separacion: float = 0.0, reposo: float = 2.0,
               invertida: bool = False, semilla: int = 0,
               canal: str = "TX") -> Traza:
    """Traza de un transmisor UART.

    error_baudios: el transmisor va a baudios*(1+error_baudios).
    separacion:    bits de reposo entre tramas.
    reposo:        bits de reposo al principio y al final.
    invertida:     nivel de reposo 0 (como RS-232 tras el MAX3232
                   visto en el lado del cable, o una UART invertida).
    """
    tb = 1.0 / (baudios * (1.0 + error_baudios))
    alto, bajo = (0, 1) if invertida else (1, 0)
    cr = Cronograma({canal: alto})
    cr.espera(reposo * tb)
    for k, byte in enumerate(datos):
        trama = bits_uart(byte, bits, paridad, parada,
                          k in paridad_mala, k in parada_mala)
        for b in trama:
            cr.pon(canal, alto if b else bajo)
            cr.espera(tb)
        cr.pon(canal, alto)
        cr.espera(separacion * tb)
    cr.espera(reposo * tb)
    return cr.traza(fs, jitter=jitter, semilla=semilla)


# ----------------------------------------------------------------- I2C

@dataclass
class TransaccionI2C:
    """Una transacción completa entre START y STOP.

    escribir:  bytes que envía el maestro tras la dirección.
    leer:      bytes que devuelve el esclavo (tras un START
               repetido si también hay escritura).
    responde:  False = nadie hace ACK a la dirección.
    nack_en:   índice del byte escrito que el esclavo rechaza.
    """

    direccion: int
    escribir: bytes = b""
    leer: bytes = b""
    diez_bits: bool = False
    responde: bool = True
    nack_en: int | None = None


def _bytes_direccion(tr: TransaccionI2C, leer: bool,
                     repetido: bool) -> list[int]:
    rw = 1 if leer else 0
    if not tr.diez_bits:
        return [(tr.direccion << 1) | rw]
    alta = 0b11110000 | ((tr.direccion >> 7) & 0b110)
    if leer and repetido:
        return [alta | 1]               # 10 bits: tras Sr basta el 1.º
    return [alta | rw, tr.direccion & 0xFF]


def senal_i2c(transacciones: list[TransaccionI2C], frecuencia: float,
              fs: float, *, estiramiento: float = 0.0,
              jitter: float = 0.0, subida: float = 0.0,
              semilla: int = 0) -> Traza:
    """Traza SDA/SCL de una o varias transacciones I2C.

    estiramiento: tiempo (s) que el esclavo retiene SCL a 0 antes
                  de cada ACK suyo (clock stretching).
    subida:       retraso de los flancos de subida (RC del bus).
    """
    T = 1.0 / frecuencia
    cr = Cronograma({"SDA": 1, "SCL": 1})

    def bit(b: int, extra: float = 0.0) -> None:
        cr.espera(T / 4)
        cr.pon("SDA", b)
        cr.espera(T / 4 + extra)
        cr.pon("SCL", 1)
        cr.espera(T / 2)
        cr.pon("SCL", 0)

    def byte(v: int, ack: int, estira: float) -> None:
        for k in range(7, -1, -1):
            bit((v >> k) & 1)
        bit(ack, estira)

    def start(repetido: bool) -> None:
        if repetido:                    # SCL está a 0: se prepara
            cr.espera(T / 4)
            cr.pon("SDA", 1)
            cr.espera(T / 4)
            cr.pon("SCL", 1)
            cr.espera(T / 4)
        cr.pon("SDA", 0)
        cr.espera(T / 2)
        cr.pon("SCL", 0)

    def stop() -> None:
        cr.espera(T / 4)
        cr.pon("SDA", 0)
        cr.espera(T / 4)
        cr.pon("SCL", 1)
        cr.espera(T / 2)
        cr.pon("SDA", 1)
        cr.espera(T)

    cr.espera(T)
    for tr in transacciones:
        start(False)
        rechazo = False
        if tr.escribir or not tr.leer:
            for v in _bytes_direccion(tr, False, False):
                byte(v, 0 if tr.responde else 1, estiramiento)
                if not tr.responde:
                    break
            rechazo = not tr.responde
            for k, v in enumerate(tr.escribir):
                if rechazo:
                    break
                nack = tr.nack_en == k
                byte(v, 1 if nack else 0, estiramiento)
                rechazo = nack
        if tr.leer and not rechazo:
            repetido = bool(tr.escribir)
            if repetido:
                start(True)
            for v in _bytes_direccion(tr, True, repetido):
                byte(v, 0 if tr.responde else 1, estiramiento)
                if not tr.responde:
                    break
            if tr.responde:
                for k, v in enumerate(tr.leer):
                    ultimo = k == len(tr.leer) - 1
                    byte(v, 1 if ultimo else 0, 0.0)
        stop()
    return cr.traza(fs, jitter=jitter, subida=subida, semilla=semilla)


# ----------------------------------------------------------------- SPI

def senal_spi(mosi: bytes, miso: bytes | None, frecuencia: float,
              fs: float, *, modo: int = 0, msb_primero: bool = True,
              bits: int = 8, cs_sube_tras_bits: int | None = None,
              jitter: float = 0.0, pausa: float = 0.0,
              semilla: int = 0) -> Traza:
    """Traza CS/SCLK/MOSI/MISO de una transacción SPI.

    modo:              0-3; CPOL = modo >> 1, CPHA = modo & 1.
    cs_sube_tras_bits: CS sube tras ese número de bits (fallo).
    pausa:             tiempo (s) con el reloj quieto entre bytes.
    """
    miso = miso if miso is not None else bytes(len(mosi))
    cpol, cpha = modo >> 1, modo & 1
    h = 0.5 / frecuencia                # medio periodo
    cr = Cronograma({"CS": 1, "SCLK": cpol, "MOSI": 0, "MISO": 0})
    orden = range(bits - 1, -1, -1) if msb_primero else range(bits)
    cr.espera(2 * h)
    cr.pon("CS", 0)
    enviados = 0
    for a, b in zip(mosi, miso):
        for k in orden:
            if cs_sube_tras_bits is not None \
                    and enviados == cs_sube_tras_bits:
                break
            if cpha == 0:               # dato listo antes del flanco
                cr.pon("MOSI", (a >> k) & 1)
                cr.pon("MISO", (b >> k) & 1)
                cr.espera(h)
                cr.pon("SCLK", 1 - cpol)    # flanco de captura
                cr.espera(h)
                cr.pon("SCLK", cpol)
            else:                       # dato cambia en el 1.er flanco
                cr.espera(h)
                cr.pon("SCLK", 1 - cpol)
                cr.pon("MOSI", (a >> k) & 1)
                cr.pon("MISO", (b >> k) & 1)
                cr.espera(h)
                cr.pon("SCLK", cpol)        # flanco de captura
            enviados += 1
        cr.espera(pausa)
    cr.espera(h)
    cr.pon("CS", 1)
    cr.espera(2 * h)
    return cr.traza(fs, jitter=jitter, semilla=semilla)


# ----------------------------------------------------------------- CSV

def guardar_csv(traza: Traza, ruta: str) -> None:
    """Guarda la traza en CSV: comentarios con ';' y una columna
    por canal (el mismo esquema que exporta sigrok)."""
    nombres = list(traza.canales)
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(f"; Samplerate: {traza.fs:g} Hz\n")
        f.write(",".join(nombres) + "\n")
        for fila in zip(*(traza.canales[c] for c in nombres)):
            f.write(",".join(map(str, fila)) + "\n")


_UNIDADES = {"hz": 1.0, "khz": 1e3, "mhz": 1e6, "ghz": 1e9}


def leer_csv(ruta: str, fs: float | None = None) -> Traza:
    """Lee un CSV de sigrok/PulseView o de guardar_csv().

    Si el archivo no dice la frecuencia de muestreo, hay que
    darla con `fs`. Las columnas de tiempo se descartan.
    """
    nombres: list[str] | None = None
    filas: list[list[int]] = []
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            linea = linea.strip()
            if not linea:
                continue
            if linea.startswith(";"):
                partes = linea[1:].split(":", 1)
                if partes[0].strip().lower() == "samplerate" \
                        and fs is None:
                    num, uni = partes[1].split()
                    fs = float(num) * _UNIDADES[uni.lower()]
                continue
            campos = [c.strip() for c in linea.split(",")]
            if nombres is None and not campos[0].isdigit():
                nombres = campos
                continue
            filas.append([int(float(c)) for c in campos])
    if fs is None:
        raise ValueError("el CSV no dice la frecuencia: pasa fs=")
    nombres = nombres or [f"D{k}" for k in range(len(filas[0]))]
    cols = {n: [fila[k] for fila in filas]
            for k, n in enumerate(nombres) if "time" not in n.lower()}
    return Traza(fs, cols)
