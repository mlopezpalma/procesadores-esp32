"""Receptor del audio que envía el proyecto 65e por UDP (capítulo 65).

Cada paquete: «EA» (2 bytes), número de secuencia (uint16), fs (uint32)
y 256 muestras int16, todo little endian. El receptor ordena por
secuencia, rellena con silencio los paquetes perdidos (y los cuenta),
guarda un WAV y dibuja el espectrograma. Si está instalado
«sounddevice», además lo reproduce.

Uso:  python -m dsp.receptor_audio [--puerto 5005] [--segundos 10]
                                   [--wav grabacion.wav] [--png esp.png]
"""
from __future__ import annotations

import argparse
import socket
import struct
import wave
from pathlib import Path

import numpy as np

CABECERA = struct.Struct("<2sHI")
N = 256


def codifica(secuencia: int, fs: int, muestras) -> bytes:
    """Lo que hace el ESP32 (para las pruebas y el simulador)."""
    m = np.asarray(muestras, dtype="<i2")
    return CABECERA.pack(b"EA", secuencia & 0xFFFF, fs) + m.tobytes()


def decodifica(paquete: bytes):
    """(secuencia, fs, muestras int16) o None si no es un paquete 65e."""
    if len(paquete) < CABECERA.size:
        return None
    marca, sec, fs = CABECERA.unpack_from(paquete)
    if marca != b"EA" or (len(paquete) - CABECERA.size) % 2:
        return None
    return sec, fs, np.frombuffer(paquete[CABECERA.size:], dtype="<i2")


class Receptor:
    """Junta los paquetes en orden; un hueco en la secuencia (módulo
    2¹⁶) es una pérdida y se rellena con ceros para no adelantar el
    tiempo."""

    def __init__(self):
        self.trozos: list[np.ndarray] = []
        self.esperada: int | None = None
        self.perdidos = 0
        self.fs = 0

    def recibe(self, paquete: bytes) -> bool:
        d = decodifica(paquete)
        if d is None:
            return False
        sec, fs, m = d
        self.fs = fs
        if self.esperada is not None:
            hueco = (sec - self.esperada) & 0xFFFF
            if hueco > 0x8000:          # llegó tarde: se descarta
                return False
            if hueco:
                self.perdidos += hueco
                self.trozos.append(np.zeros(hueco * len(m), np.int16))
        self.trozos.append(m.copy())
        self.esperada = (sec + 1) & 0xFFFF
        return True

    def senal(self) -> np.ndarray:
        return np.concatenate(self.trozos) if self.trozos else \
            np.zeros(0, np.int16)


def guarda_wav(ruta, x: np.ndarray, fs: int) -> None:
    with wave.open(str(ruta), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(np.asarray(x, dtype="<i2").tobytes())


def espectrograma(x, fs, n=512, solape=0.75):
    """(tiempos, frecuencias, dBFS): FFT con ventana de Hann por tramos
    de n muestras que se solapan; 0 dBFS = seno de fondo de escala."""
    from scipy import signal
    f, t, S = signal.spectrogram(np.asarray(x, float) / 32768.0, fs,
                                 window="hann", nperseg=n,
                                 noverlap=int(n * solape),
                                 scaling="spectrum", mode="magnitude")
    return t, f, 20 * np.log10(S * 2 + 1e-9)


def dibuja(x, fs, png) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    t, f, db = espectrograma(x, fs)
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.pcolormesh(t, f, db, cmap="gray_r", vmin=-100, vmax=0)
    ax.set_xlabel("Tiempo (s)")
    ax.set_ylabel("Frecuencia (Hz)")
    fig.tight_layout()
    fig.savefig(png, dpi=150)


def escucha(puerto: int, segundos: float, sock=None) -> Receptor:
    r = Receptor()
    s = sock or socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    if sock is None:
        s.bind(("0.0.0.0", puerto))
    s.settimeout(1.0)
    reproductor = None
    try:
        import sounddevice  # opcional
        reproductor = sounddevice
    except Exception:  # noqa: BLE001
        pass
    flujo = None
    leidas = 0
    while r.fs == 0 or leidas < segundos * r.fs:
        try:
            datos, _ = s.recvfrom(2048)
        except socket.timeout:
            if r.fs == 0:
                continue
            break
        if r.recibe(datos):
            leidas = sum(len(t) for t in r.trozos)
            if reproductor is not None:
                if flujo is None:
                    flujo = reproductor.OutputStream(r.fs, channels=1,
                                                     dtype="int16")
                    flujo.start()
                flujo.write(r.trozos[-1])
    if flujo is not None:
        flujo.stop()
    return r


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--puerto", type=int, default=5005)
    a.add_argument("--segundos", type=float, default=10)
    a.add_argument("--wav", default="grabacion.wav")
    a.add_argument("--png", default="espectrograma.png")
    o = a.parse_args(argv)
    r = escucha(o.puerto, o.segundos)
    x = r.senal()
    guarda_wav(o.wav, x, r.fs)
    dibuja(x, r.fs, o.png)
    print(f"{len(x) / r.fs:.1f} s a {r.fs} Hz, {r.perdidos} paquetes "
          f"perdidos; {Path(o.wav).resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
