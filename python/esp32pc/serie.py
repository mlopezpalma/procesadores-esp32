"""Transporte por puerto serie (pyserial 3.5) con las tramas de 57a.

- Busca la placa por VID:PID con buscar_esp32 (capítulo 17) si el
  puerto es «auto».
- Un hilo lee a trozos, desentrama y separa MEDIDAS de RESPUESTAS.
- enviar() numera la orden, espera la respuesta con esa secuencia y
  reintenta si no llega. Las órdenes de 57a son idempotentes (poner
  el LED a 1 dos veces deja el LED a 1): repetirlas no hace daño.
- Si el puerto desaparece (la placa con USB nativo se reinicia y se
  vuelve a enumerar), lo reabre cada segundo.
"""
from __future__ import annotations

import threading
import time

import serial

from . import tramas
from .mensajes import Orden, Respuesta
from .transporte import Transporte


def puerto_auto() -> str:
    from buscar_esp32 import buscar   # repo/python, capítulo 17
    placas = buscar()
    if not placas:
        raise RuntimeError("no hay ninguna placa ESP32 conectada")
    return placas[0]["puerto"]


class TransporteSerie(Transporte):
    nombre = "serie"

    def __init__(self, puerto: str = "auto", baudios: int = 115200,
                 reintentos: int = 3, plazo_respuesta: float = 0.5):
        super().__init__()
        self.puerto, self.baudios = puerto, baudios
        self.reintentos, self.plazo_resp = reintentos, plazo_respuesta
        self.desentramador = tramas.Desentramador()
        self._sec = 0
        self._esperas: dict[int, list] = {}   # sec -> [evento, resp]
        self._cerrojo = threading.Lock()
        self.s: serial.Serial | None = None

    def abrir(self) -> "TransporteSerie":
        if self.puerto == "auto":
            self.puerto = puerto_auto()
        self.s = serial.Serial(self.puerto, self.baudios, timeout=0.1)
        threading.Thread(target=self._leer, daemon=True).start()
        return self

    def _leer(self) -> None:
        while not self._parar.is_set():
            try:
                trozo = self.s.read(256)
            except (serial.SerialException, OSError, TypeError):
                self._reabrir()
                continue
            for sec, datos in self.desentramador.anadir(trozo):
                self._clasificar(sec, datos)

    def _clasificar(self, sec: int, datos: bytes) -> None:
        if datos[:1] == bytes([tramas.T_MEDIDA]):
            self._entregar(tramas.medida(datos))
        elif datos[:1] == bytes([tramas.T_RESP]):
            with self._cerrojo:
                espera = self._esperas.get(sec)
            if espera:
                espera[1] = tramas.respuesta(datos)
                espera[0].set()

    def _reabrir(self) -> None:
        try:
            self.s.close()
        except Exception:              # noqa: BLE001 - ya estaba roto
            pass
        while not self._parar.wait(1.0):
            try:
                self.s = serial.Serial(self.puerto, self.baudios,
                                       timeout=0.1)
                return
            except serial.SerialException:
                continue               # aún no ha vuelto

    def enviar(self, orden: Orden, plazo: float | None = None
               ) -> Respuesta:
        plazo = self.plazo_resp if plazo is None else plazo
        with self._cerrojo:
            self._sec = (self._sec + 1) & 0xFF
            sec = self._sec
            espera = self._esperas[sec] = [threading.Event(), None]
        t = tramas.trama(sec, tramas.datos_orden(orden))
        try:
            for _ in range(self.reintentos):
                self.s.write(t)
                if espera[0].wait(plazo):
                    return espera[1]
            raise TimeoutError(f"sin respuesta a «{orden.texto()}» "
                               f"tras {self.reintentos} intentos")
        finally:
            with self._cerrojo:
                del self._esperas[sec]

    def cerrar(self) -> None:
        super().cerrar()
        time.sleep(0.15)               # que el hilo salga de read()
        if self.s:
            self.s.close()
