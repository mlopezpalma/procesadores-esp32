"""Pasarela de reconocimiento de voz en local (capítulo de voz).

El ESP32 manda por HTTP la frase que ha grabado su detector de voz,
en WAV de 16 kHz, mono y 16 bits. La pasarela:
1. comprueba el formato y el token del dispositivo;
2. recorta el silencio de los extremos con el detector de voz;
3. si se pide, reduce el ruido con el filtro de Wiener;
4. transcribe con Whisper en este PC (faster-whisper o whisper.cpp);
5. convierte el texto en una orden de la lámpara (voz.ordenes);
6. contesta {"texto", "orden", "valor", "ms": {...}}.

Privacidad: el audio no sale del PC ni se guarda; en el registro solo
queda la hora, el dispositivo, la orden y los tiempos. El texto solo
se registra con --registrar-texto.

Rutas: POST /v1/escucha (cuerpo audio/wav, cabecera «Authorization:
Bearer <token>») y GET /v1/salud.

Uso:
  python -m voz.pasarela --token cambia-esto --motor faster-whisper
  python -m voz.pasarela --token t --motor whisper.cpp \\
      --modelo ~/modelos/ggml-small.bin
Las pruebas usan TranscriptorSimulado, que no carga ningún modelo.
"""
from __future__ import annotations

import argparse
import hmac
import json
import logging
import os
import shutil
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from llm import voz as audio          # WAV, nivel y Whisper (cap. LLM)
from . import ordenes, reduccion, vad

MAX_CUERPO = 16000 * 2 * 8 + 44       # 8 s a 16 kHz y 16 bits
BLOQUE_VAD = 256                      # 16 ms
MARGEN = 0.15                         # s de audio a cada lado de la voz
log = logging.getLogger("voz.pasarela")


class TranscriptorSimulado:
    """Devuelve las frases de una lista, una por llamada, y apunta
    cuántas muestras recibió: sirve para probar sin modelo."""

    def __init__(self, frases):
        self.frases = list(frases)
        self.recibidas: list[int] = []

    def transcribir(self, muestras, fs):
        self.recibidas.append(len(muestras))
        return self.frases.pop(0) if self.frases else ""


class TranscriptorWhisperCpp:
    """whisper.cpp por su programa de línea de órdenes (whisper-cli):
    escribe un WAV temporal, lo transcribe y lo borra."""

    def __init__(self, modelo: str, exe: str = "whisper-cli",
                 idioma: str = "es", hilos: int = 4):
        self.exe = shutil.which(exe) or exe
        self.modelo, self.idioma, self.hilos = modelo, idioma, hilos

    def transcribir(self, muestras, fs):
        with tempfile.NamedTemporaryFile(suffix=".wav") as f:
            f.write(audio.escribir_wav(muestras, fs))
            f.flush()
            r = subprocess.run(
                [self.exe, "-m", self.modelo, "-l", self.idioma, "-nt",
                 "-t", str(self.hilos), "-f", f.name],
                capture_output=True, text=True, check=True, timeout=60)
        return " ".join(r.stdout.split())


def recortar(x: np.ndarray, fs: int = 16000) -> np.ndarray:
    """Quita el silencio del principio y del final (VadSuelo), con un
    margen de MARGEN segundos para no cortar consonantes."""
    v = vad.VadSuelo()
    hay = [v.bloque(x[i:i + BLOQUE_VAD] / 32768.0)
           for i in range(0, len(x) - BLOQUE_VAD + 1, BLOQUE_VAD)]
    if not any(hay):
        return x[:0]
    i0 = hay.index(True) * BLOQUE_VAD
    i1 = (len(hay) - hay[::-1].index(True)) * BLOQUE_VAD
    m = int(MARGEN * fs)
    return x[max(0, i0 - m):min(len(x), i1 + m)]


class Pasarela:
    def __init__(self, tokens: dict[str, str], transcriptor,
                 reducir: bool = False, registrar_texto: bool = False):
        self.tokens = tokens              # token → nombre de la placa
        self.transcriptor = transcriptor
        self.reducir = reducir
        self.registrar_texto = registrar_texto
        self.brillo: dict[str, int] = {}
        self.cerrojo = threading.Lock()   # un modelo, una frase

    def placa(self, cabecera: str | None) -> str | None:
        if not cabecera or not cabecera.startswith("Bearer "):
            return None
        dado = cabecera[7:].encode()
        for tok, nombre in self.tokens.items():
            if hmac.compare_digest(dado, tok.encode()):
                return nombre
        return None

    def escuchar(self, nombre: str, wav: bytes) -> dict:
        ms = {}
        t0 = time.perf_counter()
        x = audio.preparar_entrada(wav)   # 16 kHz; rechaza el silencio
        x = recortar(x)
        if len(x) < 0.2 * audio.FS:
            raise audio.AudioNoValido("no hay una frase")
        if self.reducir:
            y = reduccion.procesar(x / 32768.0)[reduccion.RETARDO:]
            x = np.clip(np.round(y * 32768), -32768, 32767)
            x = x.astype("<i2")
        ms["preparar"] = round((time.perf_counter() - t0) * 1000, 1)
        t1 = time.perf_counter()
        with self.cerrojo:
            texto = self.transcriptor.transcribir(x, audio.FS)
        ms["transcribir"] = round((time.perf_counter() - t1) * 1000, 1)
        o = ordenes.interpretar(texto, self.brillo.get(nombre, 0))
        if o:
            self.brillo[nombre] = o["valor"]
        log.info("%s %s %s %s", nombre, o, ms,
                 texto if self.registrar_texto else "")
        return {"texto": texto, "orden": o["orden"] if o else None,
                "valor": o["valor"] if o else None,
                "segundos": round(len(x) / audio.FS, 2), "ms": ms}


def manejador(p: Pasarela):
    class M(BaseHTTPRequestHandler):
        def _json(self, codigo, datos):
            b = json.dumps(datos, ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            if self.path == "/v1/salud":
                return self._json(200, {"ok": True})
            self._json(404, {"error": "ruta desconocida"})

        def do_POST(self):
            if self.path != "/v1/escucha":
                return self._json(404, {"error": "ruta desconocida"})
            nombre = p.placa(self.headers.get("Authorization"))
            if nombre is None:
                return self._json(401, {"error": "token no válido"})
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 44 or n > MAX_CUERPO:
                return self._json(413, {"error": "tamaño no válido"})
            cuerpo = self.rfile.read(n)
            try:
                self._json(200, p.escuchar(nombre, cuerpo))
            except audio.AudioNoValido as e:
                self._json(422, {"error": str(e)})

        def log_message(self, *a):        # sin IP ni ruta en la consola
            pass
    return M


def servidor(p: Pasarela, puerto: int = 8090, host: str = "0.0.0.0"):
    return ThreadingHTTPServer((host, puerto), manejador(p))


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--token", action="append", required=True,
                   help="token de una placa (se puede repetir)")
    a.add_argument("--motor", choices=["faster-whisper", "whisper.cpp"],
                   default="faster-whisper")
    a.add_argument("--modelo", default="small",
                   help="nombre (faster-whisper) o archivo ggml")
    a.add_argument("--reducir", action="store_true",
                   help="filtro de Wiener antes de transcribir")
    a.add_argument("--registrar-texto", action="store_true")
    a.add_argument("--puerto", type=int, default=8090)
    o = a.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if o.motor == "faster-whisper":
        t = audio.TranscriptorWhisper(o.modelo, "es")
    else:
        t = TranscriptorWhisperCpp(os.path.expanduser(o.modelo))
    tokens = {tok: f"placa{i + 1}" for i, tok in enumerate(o.token)}
    s = servidor(Pasarela(tokens, t, o.reducir, o.registrar_texto),
                 o.puerto)
    print(f"Pasarela de voz en el puerto {o.puerto} ({o.motor})")
    s.serve_forever()


if __name__ == "__main__":
    main()
