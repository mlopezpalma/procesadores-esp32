"""«Panel ESP32» con PySide6 6.12 (Qt 6) y matplotlib (capítulo 58).

    python panel_qt.py                    # conexión en la ventana
    python panel_qt.py mqtt://127.0.0.1/+ # y conecta al arrancar

Vista pura: los datos y las decisiones están en panel_modelo.py y
el paso entre hilos en panel_puente.py. Un QTimer de 100 ms vacía
la cola del puente, pasa los eventos al modelo y repinta solo lo
que el modelo dice que ha cambiado.
"""
from __future__ import annotations

import os
import sys

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox,
                               QFileDialog, QGridLayout, QGroupBox,
                               QHBoxLayout, QLabel, QMainWindow,
                               QPlainTextEdit, QPushButton, QSpinBox,
                               QVBoxLayout, QWidget)

from panel_modelo import EJEMPLOS, ModeloPanel
from panel_puente import Puente


class VentanaPanel(QMainWindow):
    def __init__(self, modelo: ModeloPanel | None = None,
                 puente: Puente | None = None):
        super().__init__()
        self.modelo = modelo or ModeloPanel()
        self.puente = puente or Puente()
        self.setWindowTitle("Panel ESP32")
        self._construir()
        self.temporizador = QTimer(self)
        self.temporizador.timeout.connect(self.tic)
        self.temporizador.start(100)    # 10 veces por segundo

    # ---- montaje de la ventana
    def _construir(self) -> None:
        central = QWidget()
        v = QVBoxLayout(central)
        fila = QHBoxLayout()
        self.url = QComboBox(editable=True)
        self.url.addItems(EJEMPLOS)
        self.boton = QPushButton("Conectar")
        self.boton.clicked.connect(self.conectar_o_no)
        fila.addWidget(QLabel("Placa:"))
        fila.addWidget(self.url, 1)
        fila.addWidget(self.boton)
        v.addLayout(fila)
        self.estado = QLabel()
        v.addWidget(self.estado)
        self.temp = QLabel("—")
        self.temp.setStyleSheet("font-size: 28pt; font-weight: bold")
        self.detalle = QLabel()
        v.addWidget(self.temp)
        v.addWidget(self.detalle)
        self.figura = Figure(figsize=(6, 2.6), tight_layout=True)
        self.ejes = self.figura.add_subplot()
        (self.linea,) = self.ejes.plot([], [], "k-", lw=1)
        self.ejes.set_xlabel("s (0 = ahora)")
        self.ejes.set_ylabel("°C")
        self.lienzo = FigureCanvasQTAgg(self.figura)
        v.addWidget(self.lienzo, 1)
        v.addWidget(self._ordenes())
        self.registro = QPlainTextEdit(readOnly=True)
        self.registro.setMaximumBlockCount(500)
        v.addWidget(self.registro)
        self.setCentralWidget(central)
        self.pintar({"estado", "medida", "grafica", "registro"})

    def _ordenes(self) -> QGroupBox:
        caja = QGroupBox("Órdenes")
        g = QGridLayout(caja)
        self.led = QCheckBox("LED")
        self.led.toggled.connect(
            lambda b: self.ordenar("led", str(int(b))))
        self.periodo = QSpinBox(minimum=50, maximum=60000,
                                singleStep=50, value=1000,
                                suffix=" ms")
        enviar = QPushButton("Cambiar periodo")
        enviar.clicked.connect(
            lambda: self.ordenar("periodo", str(self.periodo.value())))
        self.grabar = QCheckBox("Grabar CSV")
        self.grabar.toggled.connect(self.grabar_o_no)
        g.addWidget(self.led, 0, 0)
        g.addWidget(self.periodo, 0, 1)
        g.addWidget(enviar, 0, 2)
        g.addWidget(self.grabar, 0, 3)
        return caja

    # ---- lo que hace el usuario: al modelo y al puente
    def conectar_o_no(self) -> None:
        if self.modelo.estado in ("conectado", "conectando"):
            self.puente.desconectar()
            return
        try:
            self.puente.conectar(self.modelo.empezar_conexion(
                self.url.currentText()))
        except ValueError as e:
            self.modelo.anotar(str(e))

    def ordenar(self, codigo: str, valor: str) -> None:
        try:
            self.puente.enviar(self.modelo.orden(codigo, valor))
        except ValueError as e:
            self.modelo.anotar(f"orden rechazada: {e}")

    def grabar_o_no(self, activar: bool) -> None:
        ruta = None
        if activar:
            ruta, _ = QFileDialog.getSaveFileName(
                self, "Grabar medidas", "medidas.csv", "CSV (*.csv)")
            if not ruta:
                self.grabar.setChecked(False)
                return
        self.modelo.grabar(ruta)

    # ---- bucle de la vista
    def tic(self) -> None:
        for tipo, dato in self.puente.drenar():
            self.modelo.procesar(tipo, dato)
        self.pintar(self.modelo.tomar_cambios())

    def pintar(self, cambios: set[str]) -> None:
        m = self.modelo
        if "estado" in cambios:
            self.estado.setText(m.texto_estado())
            self.boton.setText("Desconectar" if m.estado in
                               ("conectado", "conectando")
                               else "Conectar")
        if "medida" in cambios:
            self.temp.setText(m.texto_temp())
            self.detalle.setText(m.texto_detalle())
        if "grafica" in cambios:
            x, y = m.serie.ventana()
            self.linea.set_data(x, y)
            if x:
                self.ejes.set_xlim(-m.serie.ventana_s, 0)
                margen = max(0.5, (max(y) - min(y)) * 0.1)
                self.ejes.set_ylim(min(y) - margen, max(y) + margen)
            self.lienzo.draw_idle()     # dibuja cuando Qt pueda
        if "registro" in cambios:
            self.registro.setPlainText("\n".join(m.registro))
            barra = self.registro.verticalScrollBar()
            barra.setValue(barra.maximum())

    def closeEvent(self, evento) -> None:
        self.puente.desconectar()
        self.modelo.grabar(None)
        super().closeEvent(evento)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv if argv is None else argv
    app = QApplication(argv)
    ventana = VentanaPanel()
    if len(argv) > 1:
        ventana.url.setCurrentText(argv[1])
        ventana.conectar_o_no()
    ventana.resize(760, 680)
    ventana.show()
    if os.environ.get("PANEL_SALIR_MS"):   # prueba de humo del binario
        QTimer.singleShot(int(os.environ["PANEL_SALIR_MS"]), app.quit)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
