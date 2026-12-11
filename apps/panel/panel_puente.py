"""Puente entre los hilos de esp32pc y el hilo de la ventana.

Ni Qt ni Tk permiten tocar la ventana desde otro hilo, y esp32pc
entrega las medidas en el hilo de cada transporte. El puente lo
resuelve con una cola: los hilos solo ponen eventos («medida»,
«conectado», «respuesta», «error»), y la ventana los saca con
drenar() desde un temporizador suyo (QTimer o after() de Tk), en
su propio hilo. Conectar y enviar pueden tardar segundos (buscar
una placa BLE, esperar una respuesta), así que van en hilos aparte:
la ventana nunca se congela.
"""
from __future__ import annotations

import queue
import threading

import panel_modelo  # noqa: F401 - pone repo/python en sys.path
from esp32pc import conectar


class Puente:
    def __init__(self, fabrica=conectar):
        self.fabrica = fabrica          # en pruebas, una falsa
        self.eventos: queue.Queue = queue.Queue()
        self.t = None

    def _en_hilo(self, funcion) -> None:
        threading.Thread(target=funcion, daemon=True).start()

    def conectar(self, url: str) -> None:
        def trabajo():
            try:
                t = self.fabrica(url)
                t.al_medir(lambda m: self.eventos.put(("medida", m)))
                self.t = t.abrir()
                self.eventos.put(("conectado", url))
            except Exception as e:      # noqa: BLE001 - a la ventana
                self.eventos.put(("error", f"no conecta: {e}"))
        self._en_hilo(trabajo)

    def desconectar(self) -> None:
        t, self.t = self.t, None

        def trabajo():
            if t:
                t.cerrar()
            self.eventos.put(("desconectado", ""))
        self._en_hilo(trabajo)

    def enviar(self, orden) -> None:
        t = self.t

        def trabajo():
            try:
                self.eventos.put(("respuesta", t.enviar(orden)))
            except Exception as e:      # noqa: BLE001
                self.eventos.put(("error", f"{orden.texto()}: {e}"))
        if t is None:
            self.eventos.put(("error", "no hay conexión"))
        else:
            self._en_hilo(trabajo)

    def drenar(self, maximo: int = 500) -> list[tuple]:
        """Eventos pendientes, como mucho `maximo` por llamada: con
        una avalancha de medidas la ventana sigue respondiendo."""
        salida = []
        while len(salida) < maximo:
            try:
                salida.append(self.eventos.get_nowait())
            except queue.Empty:
                break
        return salida
