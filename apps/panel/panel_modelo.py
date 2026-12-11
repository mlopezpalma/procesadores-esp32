"""Modelo del «Panel ESP32» (capítulo 58): todo lo que no es ventana.

La vista (Qt en panel_qt.py, Tk en panel_tk.py) solo pinta lo que
el modelo dice y le pasa lo que hace el usuario. Así la lógica se
prueba con pytest sin abrir ninguna ventana, y las dos vistas se
comportan igual. El modelo no es seguro entre hilos a propósito:
solo lo toca el hilo de la ventana (ver panel_puente.py).
"""
from __future__ import annotations

import sys
import time
from collections import deque
from pathlib import Path

try:                                    # repo/python, capítulo 57
    import esp32pc  # noqa: F401
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]
                           / "python"))

from esp32pc.grafica import SerieTemporal  # noqa: E402
from esp32pc.mensajes import Medida, Orden, Respuesta  # noqa: E402
from esp32pc.registro import RegistroCsv  # noqa: E402

EJEMPLOS = ["serie:auto", "mqtt://127.0.0.1/+", "udp://:4210",
            "http://192.168.1.50", "ws://192.168.1.50/ws", "ble:auto"]


def decimal(x: float, dec: int = 2) -> str:
    """21.5 -> «21,50»: coma decimal, como en el resto del libro."""
    return f"{x:.{dec}f}".replace(".", ",")


class ModeloPanel:
    def __init__(self, ventana_s: float = 60.0, max_registro: int = 500,
                 reloj=time.time):
        self.serie = SerieTemporal(ventana_s)
        self.registro: deque[str] = deque(maxlen=max_registro)
        self.reloj = reloj
        self.estado = "desconectado"    # conectando, conectado, error
        self.url = ""
        self.ultima: Medida | None = None
        self.n = 0
        self.csv: RegistroCsv | None = None
        self.cambios: set[str] = set()  # qué partes hay que repintar

    # ---- eventos que llegan del puente
    def procesar(self, tipo: str, dato) -> None:
        if tipo == "medida":
            self._medida(dato)
        elif tipo == "conectado":
            self.estado, self.url = "conectado", dato
            self.anotar(f"conectado a {dato}")
        elif tipo == "desconectado":
            self.estado = "desconectado"
            self.anotar("desconectado")
        elif tipo == "respuesta":
            r: Respuesta = dato
            self.anotar(("✓ " if r.ok else "✗ ") + r.texto)
        elif tipo == "error":
            if self.estado == "conectando":
                self.estado = "error"
            self.anotar(f"error: {dato}")
        else:
            raise ValueError(f"evento desconocido: {tipo}")
        self.cambios.add("estado")

    def _medida(self, m: Medida) -> None:
        self.ultima, self.n = m, self.n + 1
        self.serie.anadir(m)
        if self.csv:
            self.csv.anotar(m)
        self.cambios |= {"medida", "grafica"}

    def anotar(self, texto: str) -> None:
        hora = time.strftime("%H:%M:%S", time.localtime(self.reloj()))
        self.registro.append(f"[{hora}] {texto}")
        self.cambios.add("registro")

    def tomar_cambios(self) -> set[str]:
        """Lo que ha cambiado desde la última vez (y lo olvida)."""
        c, self.cambios = self.cambios, set()
        return c

    # ---- lo que pide el usuario
    def empezar_conexion(self, url: str) -> str:
        url = url.strip()
        if not url:
            raise ValueError("escribe a qué conectar: serie:auto...")
        self.estado, self.url = "conectando", url
        self.anotar(f"conectando a {url}…")
        self.cambios.add("estado")
        return url

    def orden(self, codigo: str, valor_texto: str) -> Orden:
        """Orden validada desde el formulario; ValueError si no vale."""
        if self.estado != "conectado":
            raise ValueError("no hay conexión")
        try:
            valor = int(valor_texto)
        except ValueError:
            raise ValueError(f"«{valor_texto}» no es un número") \
                from None
        o = Orden(codigo, valor)        # comprueba los límites
        self.anotar(f"→ {o.texto()}")
        return o

    def grabar(self, ruta: str | Path | None) -> None:
        """Empieza (con ruta) o termina (con None) el registro CSV."""
        if self.csv:
            self.csv.cerrar()
            self.anotar(f"CSV cerrado: {self.csv.filas} filas")
            self.csv = None
        if ruta:
            self.csv = RegistroCsv(ruta)
            self.anotar(f"grabando en {ruta}")

    # ---- textos que pinta la vista
    def texto_temp(self) -> str:
        if not self.ultima or self.ultima.temp is None:
            return "—"
        return f"{decimal(self.ultima.temp)} °C"

    def texto_estado(self) -> str:
        if self.estado == "conectado":
            return f"conectado: {self.url} · {self.n} medidas"
        return {"conectando": f"conectando a {self.url}…",
                "error": "sin conexión (mira el registro)"}.get(
                    self.estado, "desconectado")

    def texto_detalle(self) -> str:
        m = self.ultima
        if not m:
            return ""
        est = self.serie.estadisticas()
        return (f"placa {m.id or '?'} por {m.origen} · t = "
                f"{decimal(m.t_ms / 1000, 1)} s · LED "
                f"{'encendido' if m.led else 'apagado'} · mín. "
                f"{decimal(est['min'])} · máx. {decimal(est['max'])}")
