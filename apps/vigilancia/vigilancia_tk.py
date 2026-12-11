"""Aplicación de escritorio de la cámara 76a (Tkinter).

Muestra cada cámara con su estado, la última foto y los eventos, y
permite armarla o desarmarla. Lo que no es ventana está en
python/vigilancia/modelo.py (probado con pytest). paho-mqtt entrega
los mensajes en su hilo; la ventana los recoge de una cola con
after(), en el suyo (capítulo 58).

    python vigilancia_tk.py --host 192.168.1.10
"""
from __future__ import annotations

import argparse
import io
import queue
import sys
import tkinter as tk
from pathlib import Path
from tkinter import ttk

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import paho.mqtt.client as mqtt  # noqa: E402
from PIL import Image, ImageTk  # noqa: E402

from vigilancia import protocolo as P  # noqa: E402
from vigilancia.modelo import ModeloVigilancia  # noqa: E402


class VentanaVigilancia:
    def __init__(self, raiz: tk.Tk, modelo: ModeloVigilancia,
                 cliente: mqtt.Client | None):
        self.raiz, self.m, self.cliente = raiz, modelo, cliente
        self.cola: queue.Queue = queue.Queue()
        self.foto_tk = None                 # Tk necesita la referencia
        raiz.title("Cámaras del capítulo 76")
        izq = ttk.Frame(raiz, padding=6)
        izq.pack(side="left", fill="y")
        self.lista = tk.Listbox(izq, width=22, exportselection=False)
        self.lista.pack(fill="y", expand=True)
        self.lista.bind("<<ListboxSelect>>", lambda e: self.pintar())
        for texto, armar in (("Armar", True), ("Desarmar", False)):
            ttk.Button(izq, text=texto, command=lambda a=armar:
                       self.ordenar(a)).pack(fill="x")
        der = ttk.Frame(raiz, padding=6)
        der.pack(side="left", fill="both", expand=True)
        self.estado = ttk.Label(der, text="sin datos")
        self.estado.pack(anchor="w")
        self.imagen = ttk.Label(der)
        self.imagen.pack()
        self.eventos = tk.Listbox(der, height=10, width=60)
        self.eventos.pack(fill="both", expand=True)
        self.raiz.after(100, self.drenar)

    def seleccion(self) -> str | None:
        s = self.lista.curselection()
        ids = sorted(self.m.camaras)
        return ids[s[0]] if s else (ids[0] if ids else None)

    def drenar(self) -> None:
        while not self.cola.empty():
            tema, carga = self.cola.get()
            self.m.procesar(tema, carga)
        if self.m.cambios:
            self.m.cambios.clear()
            self.pintar()
        self.raiz.after(100, self.drenar)

    def pintar(self) -> None:
        ids = sorted(self.m.camaras)
        if list(self.lista.get(0, "end")) != ids:
            self.lista.delete(0, "end")
            for i in ids:
                self.lista.insert("end", i)
        cid = self.seleccion()
        if cid is None:
            return
        c = self.m.camaras[cid]
        e = c.estado
        self.estado.config(text=(
            f"{cid}: {c.disponible} · "
            f"{'armada' if e.get('armada') else 'desarmada'} · "
            f"{'PRIVADA · ' if e.get('privada') else ''}"
            f"{'persona' if e.get('persona') else 'nadie'} · "
            f"{e.get('eventos', 0)} eventos"))
        if c.ultima_foto:
            img = Image.open(io.BytesIO(c.ultima_foto))
            self.foto_tk = ImageTk.PhotoImage(img)
            self.imagen.config(image=self.foto_tk)
        self.eventos.delete(0, "end")
        for ev in c.eventos:
            self.eventos.insert("end", f"{ev.evento:4d} {ev.tipo:6s} "
                                f"p={ev.p:.2f} fotos={ev.fotos} "
                                f"{ev.dur_s} s")

    def ordenar(self, armar: bool) -> None:
        cid = self.seleccion()
        if cid and self.cliente:
            tema, carga = self.m.orden(cid, armar)
            self.cliente.publish(tema, carga, qos=1, retain=False)


def main() -> None:
    ap = argparse.ArgumentParser(description="Cámaras del capítulo 76")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--puerto", type=int, default=1883)
    ap.add_argument("--carpeta", default="fotos-75")
    a = ap.parse_args()
    modelo = ModeloVigilancia(a.carpeta)
    modelo.purgar()
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    raiz = tk.Tk()
    v = VentanaVigilancia(raiz, modelo, c)
    c.on_connect = lambda c, u, f, r, p: c.subscribe(P.SUSCRIPCION, 1)
    c.on_message = lambda c, u, msg: v.cola.put((msg.topic,
                                                 msg.payload))
    c.connect_async(a.host, a.puerto)
    c.loop_start()
    raiz.mainloop()
    c.loop_stop()


if __name__ == "__main__":
    main()
