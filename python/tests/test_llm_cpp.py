"""Las cabeceras C++ de repo/lib/llm_libro (capítulo 71), compiladas
con g++ en el PC con el arnés arnes_llm.cpp.

1. Fragmentado + LectorSse leen el flujo de la API tal como lo envía
   llm.api_simulada, troceado en «chunked» de tamaños raros, y dan el
   mismo texto que el JSON.
2. Una línea «data:» más larga que el búfer se marca como truncada.
3. ordenes_libro.h rechaza lo que no está en la lista blanca, lo que
   se sale del rango, las órdenes repetidas y el relé que conmuta
   demasiado deprisa.
4. wav_libro.h escribe la misma cabecera de 44 bytes que el módulo
   wave de Python y la vuelve a leer.
"""
from __future__ import annotations

import io
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
LIB = AQUI.parent.parent / "lib" / "llm_libro" / "src"
sys.path.insert(0, str(AQUI.parent))


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("llm") / "arnes"
    subprocess.run([gpp, "-std=c++17", "-Wall", "-Werror", "-I", str(LIB),
                    str(AQUI / "arnes_llm.cpp"), "-o", str(exe)],
                   check=True)
    return exe


def chunked(cuerpo: bytes, tamanos=(1, 7, 64, 3, 500)) -> bytes:
    out, i, k = b"", 0, 0
    while i < len(cuerpo):
        n = tamanos[k % len(tamanos)]
        trozo = cuerpo[i:i + n]
        ext = b";x=1" if k == 2 else b""          # extensión rara
        out += f"{len(trozo):X}".encode() + ext + b"\r\n" + trozo + b"\r\n"
        i, k = i + n, k + 1
    return out + b"0\r\n\r\n"


def flujo_simulado(texto: str) -> bytes:
    """Los eventos que emite la API simulada para un texto."""
    from llm.api_simulada import ApiSimulada

    class Falso:
        def __init__(self):
            self.wfile = io.BytesIO()

        def send_response(self, *a):
            pass

        def send_header(self, *a):
            pass

        def end_headers(self):
            pass

    f = Falso()
    m = {"id": "msg_1", "type": "message", "role": "assistant",
         "model": "claude-sonnet-5-5",
         "content": [{"type": "text", "text": texto}],
         "stop_reason": "end_turn", "stop_sequence": None,
         "usage": {"input_tokens": 12, "output_tokens": 9}}
    ApiSimulada._emitir_sse(None, f, m)
    return f.wfile.getvalue()


def test_sse_reconstruye_el_texto(arnes):
    texto = "El bus I2C usa dos hilos con drenador abierto."
    r = subprocess.run([str(arnes), "sse"], capture_output=True,
                       input=chunked(flujo_simulado(texto)), check=True)
    lineas = r.stdout.decode().splitlines()
    assert lineas[-1] == "fin=1 error=0"
    eventos = [l.split("|") for l in lineas[:-1]]
    nombres = [e[0] for e in eventos]
    assert nombres[0] == "message_start" and nombres[-1] == "message_stop"
    assert "ping" in nombres
    trozos = [json.loads(e[1])["delta"]["text"] for e in eventos
              if e[0] == "content_block_delta"]
    assert "".join(trozos) == texto
    assert all(e[2] == "0" for e in eventos)


def test_sse_linea_larga_se_marca(arnes):
    cuerpo = (b"event: x\ndata: " + b"a" * 200 + b"\n\n"
              b": comentario\r\ndata: corto\r\n\r\n")
    r = subprocess.run([str(arnes), "sse64"], capture_output=True,
                       input=chunked(cuerpo), check=True)
    lineas = r.stdout.decode().splitlines()
    assert lineas[0].startswith("x|") and lineas[0].endswith("|1")
    assert lineas[1] == "message|corto|0"


def test_ordenes_lista_blanca_y_guardian(arnes):
    entrada = "\n".join([
        "luz 40 1 0",          # ok
        "luz 40 1 10",         # mismo id: repetida
        "luz 101 2 20",        # fuera de rango
        "abrir 1 3 30",        # no permitida
        "rele 1 4 1000",       # ok
        "rele 0 5 2500",       # 1,5 s después: demasiado pronto
        "rele 0 6 3000",       # 2,0 s después: ok
        "luz 0 -1 4000",       # id negativo
    ]) + "\n"
    r = subprocess.run([str(arnes), "ordenes"], capture_output=True,
                       input=entrada.encode(), check=True)
    assert r.stdout.decode().splitlines() == [
        "ok", "orden repetida", "fuera de rango", "orden no permitida",
        "ok", "relé: demasiado pronto", "ok", "id no válido"]


def test_wav_igual_que_python(arnes):
    r = subprocess.run([str(arnes), "wav", "48000", "16000"],
                       capture_output=True, check=True)
    hexa, leido = r.stdout.decode().splitlines()
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(bytes(96000))
    assert bytes.fromhex(hexa) == b.getvalue()[:44]
    assert leido == "1 16000 96000"
