"""Figura 58-ventana: la ventana real del Panel ESP32 (panel_qt.py),
dibujada sin pantalla (QT_QPA_PLATFORM=offscreen) y conectada al
ESP32 simulado por HTTP (esp32pc/simulado.py) durante unos segundos.
Se captura con QWidget.grab(), se pasa a grises y se guarda a 300 ppp
con 4,7 in de ancho.
"""
import os
import sys
import time

os.environ["QT_QPA_PLATFORM"] = "offscreen"
import tiempos  # noqa: E402

REPO = tiempos.AQUI.parent
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "apps" / "panel"))
from PIL import Image  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from esp32pc import conectar, simulado  # noqa: E402
from panel_puente import Puente  # noqa: E402
from panel_qt import VentanaPanel  # noqa: E402

app = QApplication([])
placa = simulado.PlacaSimulada("a1b2c3", periodo_ms=100)
placa.t0 -= 50                       # media onda del seno ya pasada
with simulado.HttpSimulada(placa=placa) as srv:
    puente = Puente(lambda url: conectar(url, periodo=0.1))
    v = VentanaPanel(puente=puente)
    v.modelo.serie.ventana_s = 20
    v.resize(760, 640)
    v.url.setCurrentText(f"http://127.0.0.1:{srv.puerto}")
    v.conectar_o_no()
    fin = time.monotonic() + 8
    while time.monotonic() < fin:
        app.processEvents()
        time.sleep(0.02)
    v.led.setChecked(True)
    fin = time.monotonic() + 1.5
    while time.monotonic() < fin:
        app.processEvents()
        time.sleep(0.02)
    ruta = tiempos.AQUI / "png" / "58-ventana.png"
    v.grab().save(str(ruta))
    puente.desconectar()
img = Image.open(ruta).convert("L")
ancho = int(4.7 * 300)
img = img.resize((ancho, int(img.height * ancho / img.width)),
                 Image.LANCZOS)
img.save(ruta, dpi=(300, 300))
