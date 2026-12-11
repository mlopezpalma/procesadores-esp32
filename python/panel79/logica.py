"""La lógica del panel 79a (panel_logica.c), compilada con gcc y llamada con ctypes.

Es el mismo archivo C que compila el ESP32: lo que se prueba aquí es lo que corre en la placa.

    p = Panel.compilar(carpeta)      # gcc -shared una vez
    tema, carga = p.orden(0, True, 128, t_ms=0)
    p.mensaje("zigbee2mqtt/salon/lampara", '{"state":"ON"}')
"""
from __future__ import annotations

import ctypes
import shutil
import subprocess
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SRC = AQUI.parents[1] / "proyectos" / "79a-panel-domotico" / "src"
SIN_HORA = 0xFFFFFFFF
ESTADOS = {0: "desconocido", 1: "apagado", 2: "encendido"}


def compilar(carpeta: Path) -> Path:
    """Compila panel_logica.c y el arnés en una biblioteca compartida."""
    gcc = shutil.which("gcc") or shutil.which("cc")
    if not gcc:
        raise FileNotFoundError("gcc")
    so = Path(carpeta) / "libpanel79.so"
    subprocess.run([gcc, "-std=c99", "-Wall", "-Wextra", "-Werror", "-O1", "-shared", "-fPIC",
                    "-I", str(SRC), str(SRC / "panel_logica.c"), str(AQUI / "arnes_panel.c"),
                    "-o", str(so)], check=True, capture_output=True, text=True)
    return so


class Panel:
    """Un panel_t en memoria de Python y las funciones de panel_logica.c."""

    def __init__(self, so: Path):
        self.lib = lib = ctypes.CDLL(str(so))
        lib.arnes_tamano.restype = ctypes.c_size_t
        lib.arnes_valor.restype = ctypes.c_float
        lib.panel_mensaje.restype = ctypes.c_uint32
        lib.panel_mensaje.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_uint32]
        lib.panel_tick.restype = ctypes.c_uint32
        lib.panel_tick.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        lib.panel_orden.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint32,
                                    ctypes.c_char_p, ctypes.c_size_t, ctypes.c_char_p, ctypes.c_size_t]
        lib.panel_suscripcion.restype = ctypes.c_char_p
        lib.panel_suscripcion.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_size_t]
        self.buf = ctypes.create_string_buffer(lib.arnes_tamano())
        self.p = ctypes.cast(self.buf, ctypes.c_void_p)
        lib.panel_iniciar(self.p)
        self.n_aparatos = lib.arnes_n_aparatos()

    @classmethod
    def compilar(cls, carpeta: Path) -> "Panel":
        return cls(compilar(carpeta))

    def orden(self, i: int, encender: bool, brillo: int = -1, t_ms: int = 0,
              nt: int = 96, nc: int = 64) -> tuple[str, str] | None:
        tema, carga = ctypes.create_string_buffer(nt), ctypes.create_string_buffer(nc)
        if not self.lib.panel_orden(self.p, i, int(encender), brillo, t_ms, tema, nt, carga, nc):
            return None
        return tema.value.decode(), carga.value.decode()

    def mensaje(self, tema: str, carga: str | bytes, s_dia: int = SIN_HORA) -> int:
        c = carga if isinstance(carga, bytes) else carga.encode()
        return self.lib.panel_mensaje(self.p, tema.encode(), c, s_dia)

    def tick(self, t_ms: int) -> int:
        return self.lib.panel_tick(self.p, t_ms)

    def suscripciones(self) -> list[str]:
        out, b = [], ctypes.create_string_buffer(96)
        while (t := self.lib.panel_suscripcion(len(out), b, 96)) is not None:
            out.append(t.decode())
        return out

    def aparato(self, i: int) -> dict:
        L = self.lib
        return {"estado": ESTADOS[L.arnes_estado(self.p, i)], "brillo": L.arnes_brillo(self.p, i),
                "pendiente": bool(L.arnes_pendiente(self.p, i)), "fallo": bool(L.arnes_fallo(self.p, i)),
                "disponible": bool(L.arnes_disponible(self.p, i))}

    def sensor(self, j: int) -> tuple[float, bool]:
        return self.lib.arnes_valor(self.p, j), bool(self.lib.arnes_valido(self.p, j))

    def dia(self, j: int) -> list[int | None]:
        vacio = -32768
        return [None if (v := self.lib.arnes_dia(self.p, j, k)) == vacio else v for k in range(288)]
