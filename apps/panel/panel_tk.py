"""El mismo panel con Tkinter, que viene con Python (capítulo 58).

    python panel_tk.py serie:auto

Más sencillo que el de Qt: sin matplotlib (la gráfica es una línea
en un Canvas) y sin diálogos. Usa el mismo modelo y el mismo puente;
el temporizador es after() de Tk en lugar de QTimer.
"""
from __future__ import annotations

import os
import sys
import tkinter as tk
from tkinter import ttk

from panel_modelo import EJEMPLOS, ModeloPanel
from panel_puente import Puente

ANCHO, ALTO = 560, 180              # píxeles del lienzo


def puntos(x: list[float], y: list[float], ventana_s: float,
           ancho: int = ANCHO, alto: int = ALTO) -> list[float]:
    """Serie -> coordenadas del Canvas (y crece hacia abajo)."""
    if len(x) < 2:
        return []
    lo, hi = min(y), max(y)
    rango = max(hi - lo, 0.5)
    salida = []
    for xi, yi in zip(x, y):
        salida.append((xi + ventana_s) / ventana_s * (ancho - 10) + 5)
        salida.append(alto - 10 - (yi - lo) / rango * (alto - 20))
    return salida


class PanelTk:
    def __init__(self, raiz: tk.Tk, modelo=None, puente=None):
        self.raiz = raiz
        self.modelo = modelo or ModeloPanel()
        self.puente = puente or Puente()
        raiz.title("Panel ESP32 (Tk)")
        arriba = ttk.Frame(raiz, padding=6)
        arriba.pack(fill="x")
        self.url = ttk.Combobox(arriba, values=EJEMPLOS, width=40)
        self.url.set(EJEMPLOS[0])
        self.url.pack(side="left", fill="x", expand=True)
        self.boton = ttk.Button(arriba, text="Conectar",
                                command=self.conectar_o_no)
        self.boton.pack(side="left", padx=4)
        self.estado = ttk.Label(raiz)
        self.estado.pack(anchor="w", padx=6)
        self.temp = ttk.Label(raiz, font=("TkDefaultFont", 24, "bold"))
        self.temp.pack(anchor="w", padx=6)
        self.lienzo = tk.Canvas(raiz, width=ANCHO, height=ALTO,
                                bg="white")
        self.lienzo.pack(padx=6, pady=4)
        self.led = tk.IntVar()
        ttk.Checkbutton(raiz, text="LED", variable=self.led,
                        command=self.ordenar_led).pack(anchor="w",
                                                       padx=6)
        self.registro = tk.Text(raiz, height=8, width=70)
        self.registro.pack(fill="both", expand=True, padx=6, pady=6)
        self.tic()

    def conectar_o_no(self) -> None:
        if self.modelo.estado in ("conectado", "conectando"):
            self.puente.desconectar()
            return
        try:
            self.puente.conectar(self.modelo.empezar_conexion(
                self.url.get()))
        except ValueError as e:
            self.modelo.anotar(str(e))

    def ordenar_led(self) -> None:
        try:
            self.puente.enviar(self.modelo.orden("led",
                                                 str(self.led.get())))
        except ValueError as e:
            self.modelo.anotar(f"orden rechazada: {e}")

    def tic(self) -> None:
        for tipo, dato in self.puente.drenar():
            self.modelo.procesar(tipo, dato)
        c, m = self.modelo.tomar_cambios(), self.modelo
        if "estado" in c:
            self.estado.config(text=m.texto_estado())
            self.boton.config(text="Desconectar" if m.estado in
                              ("conectado", "conectando")
                              else "Conectar")
        if "medida" in c:
            self.temp.config(text=m.texto_temp())
        if "grafica" in c:
            self.lienzo.delete("serie")
            p = puntos(*m.serie.ventana(), m.serie.ventana_s)
            if p:
                self.lienzo.create_line(*p, tags="serie")
        if "registro" in c:
            self.registro.delete("1.0", "end")
            self.registro.insert("end", "\n".join(m.registro))
            self.registro.see("end")
        self.raiz.after(100, self.tic)   # otra vez dentro de 100 ms


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    raiz = tk.Tk()
    panel = PanelTk(raiz)
    if len(argv) > 1:
        panel.url.set(argv[1])
        panel.conectar_o_no()
    if os.environ.get("PANEL_SALIR_MS"):   # prueba de humo del binario
        raiz.after(int(os.environ["PANEL_SALIR_MS"]), raiz.destroy)
    raiz.mainloop()
    panel.puente.desconectar()
    return 0


if __name__ == "__main__":
    sys.exit(main())
