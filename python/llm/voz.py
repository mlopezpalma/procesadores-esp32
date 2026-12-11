"""Audio para el asistente de voz (capítulo 71).

El ESP32 manda un WAV de 16 kHz, mono y 16 bits. La pasarela:
1. comprueba el formato y que no sea silencio (no paga por nada);
2. lo transcribe a texto con un Transcriptor;
3. pide la respuesta al modelo;
4. la convierte en voz con un Sintetizador y la devuelve en un WAV
   con el mismo formato, que el ESP32 manda al MAX98357.

Transcriptores y sintetizadores son intercambiables. Los locales no
sacan la voz de casa; los servicios en la nube suelen ir mejor con
ruido, pero la grabación sale de tu red. Las pruebas usan versiones
falsas que no cargan ningún modelo.
"""
from __future__ import annotations

import io
import math
import shutil
import subprocess
import wave
from typing import Protocol

import numpy as np

FS = 16000              # frecuencia de muestreo del ESP32 (Hz)
UMBRAL_SILENCIO = -50.0  # dBFS: por debajo no se transcribe


class AudioNoValido(ValueError):
    pass


def leer_wav(datos: bytes) -> tuple[int, np.ndarray]:
    """(frecuencia, muestras int16) de un WAV PCM mono de 16 bits."""
    try:
        with wave.open(io.BytesIO(datos)) as w:
            if w.getnchannels() != 1 or w.getsampwidth() != 2:
                raise AudioNoValido("hace falta mono y 16 bits")
            crudo = w.readframes(w.getnframes())
            return w.getframerate(), np.frombuffer(crudo, "<i2")
    except (wave.Error, EOFError) as e:
        raise AudioNoValido(f"WAV no válido: {e}") from e


def escribir_wav(muestras: np.ndarray, fs: int = FS) -> bytes:
    """WAV PCM mono de 16 bits con cabecera de 44 bytes."""
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(np.asarray(muestras, "<i2").tobytes())
    return b.getvalue()


def nivel_dbfs(muestras: np.ndarray) -> float:
    """Nivel RMS en dBFS (un seno de amplitud 32767 da −3 dBFS)."""
    if len(muestras) == 0:
        return -math.inf
    x = muestras.astype(np.float64) - np.mean(muestras)
    rms = math.sqrt(float(np.mean(x * x)))
    return 20 * math.log10(rms / 32768) if rms > 0 else -math.inf


def remuestrear(x: np.ndarray, fs_origen: int, fs_destino: int
                ) -> np.ndarray:
    """Interpolación lineal: basta para voz, no para música."""
    if fs_origen == fs_destino:
        return x
    n = int(round(len(x) * fs_destino / fs_origen))
    t = np.arange(n) * fs_origen / fs_destino
    y = np.interp(t, np.arange(len(x)), x.astype(np.float64))
    return np.clip(np.round(y), -32768, 32767).astype("<i2")


class Transcriptor(Protocol):
    def transcribir(self, muestras: np.ndarray, fs: int) -> str: ...


class Sintetizador(Protocol):
    def sintetizar(self, texto: str) -> tuple[int, np.ndarray]: ...


class TranscriptorWhisper:
    """Transcripción local con faster-whisper (modelo Whisper en int8).

    El modelo se descarga la primera vez; «small» va bien en un PC
    sin GPU para frases cortas. Nada sale del PC.
    """

    def __init__(self, modelo: str = "small", idioma: str = "es"):
        from faster_whisper import WhisperModel   # importación tardía
        self.modelo = WhisperModel(modelo, device="cpu",
                                   compute_type="int8")
        self.idioma = idioma

    def transcribir(self, muestras, fs):
        x = remuestrear(muestras, fs, 16000).astype(np.float32) / 32768
        trozos, _ = self.modelo.transcribe(x, language=self.idioma)
        return " ".join(t.text.strip() for t in trozos).strip()


class SintetizadorEspeak:
    """Voz local con espeak-ng (robótica, pero ligera y libre)."""

    def __init__(self, voz: str = "es"):
        self.exe = shutil.which("espeak-ng")
        if not self.exe:
            raise FileNotFoundError("instala espeak-ng")
        self.voz = voz

    def sintetizar(self, texto):
        r = subprocess.run([self.exe, "-v", self.voz, "--stdout",
                            texto], capture_output=True, check=True,
                           timeout=30)
        return leer_wav(r.stdout)


def preparar_entrada(wav: bytes, max_s: float = 8.0) -> np.ndarray:
    """Comprueba el WAV del ESP32 y devuelve sus muestras a 16 kHz."""
    fs, x = leer_wav(wav)
    if len(x) > max_s * fs:
        raise AudioNoValido(f"más de {max_s:g} s de audio")
    if nivel_dbfs(x) < UMBRAL_SILENCIO:
        raise AudioNoValido("solo hay silencio")
    return remuestrear(x, fs, FS)


def respuesta_en_wav(sint: Sintetizador, texto: str) -> bytes:
    """Voz de la respuesta en WAV de 16 kHz, mono, 16 bits."""
    fs, x = sint.sintetizar(texto)
    return escribir_wav(remuestrear(x, fs, FS), FS)
