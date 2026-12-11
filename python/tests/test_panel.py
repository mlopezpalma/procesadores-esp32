"""Pruebas del «Panel ESP32» (capítulo 58, repo/apps/panel).

1. El modelo, sin ventana: lo que hace el panel con cada evento.
2. El puente, sin ventana, con transportes reales de esp32pc contra
   el ESP32 simulado (HTTP) y con una fábrica que falla.
3. Prueba de humo de la ventana Qt con QT_QPA_PLATFORM=offscreen:
   se crea, conecta, pinta y envía una orden sin pantalla.
4. La ventana Tk, si hay pantalla (oculta con withdraw()).
"""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))
sys.path.insert(0, str(AQUI.parents[1] / "apps" / "panel"))

from esp32pc import Medida, Respuesta, simulado  # noqa: E402
from panel_modelo import ModeloPanel, decimal  # noqa: E402
from panel_puente import Puente  # noqa: E402


def esperar(puente, modelo, condicion, segundos=5.0):
    """Vacía el puente en el modelo hasta que se cumpla la condición
    (lo que haría el temporizador de la ventana)."""
    fin = time.monotonic() + segundos
    while time.monotonic() < fin:
        for tipo, dato in puente.drenar():
            modelo.procesar(tipo, dato)
        if condicion():
            return True
        time.sleep(0.02)
    return False


# ------------------------------------------------------------ modelo
def test_modelo_medidas_y_textos():
    m = ModeloPanel(reloj=lambda: 0)
    assert m.texto_temp() == "—" and m.texto_estado() == "desconectado"
    m.empezar_conexion(" serie:auto ")
    m.procesar("conectado", "serie:auto")
    for k in range(3):
        m.procesar("medida", Medida(1000 * k, 21.5 + k, True, "p1",
                                    "serie", t_pc=100 + k))
    assert m.texto_temp() == "23,50 °C"
    assert m.texto_estado() == "conectado: serie:auto · 3 medidas"
    assert "mín. 21,50 · máx. 23,50" in m.texto_detalle()
    assert m.tomar_cambios() >= {"estado", "medida", "grafica",
                                 "registro"}
    assert m.tomar_cambios() == set()     # ya se tomaron


def test_modelo_ordenes_validadas():
    m = ModeloPanel()
    with pytest.raises(ValueError, match="no hay conexión"):
        m.orden("led", "1")
    m.procesar("conectado", "x")
    assert m.orden("periodo", "500").texto() == "periodo 500"
    for codigo, valor in (("periodo", "10"), ("led", "sí"),
                          ("motor", "1")):
        with pytest.raises(ValueError):
            m.orden(codigo, valor)
    with pytest.raises(ValueError):
        m.empezar_conexion("   ")


def test_modelo_registro_acotado_y_errores():
    m = ModeloPanel(max_registro=3, reloj=lambda: 0)
    m.empezar_conexion("ble:auto")
    m.procesar("error", "no se ve el servicio de 45b")
    assert m.estado == "error"
    for k in range(5):
        m.procesar("respuesta", Respuesta(k % 2 == 0, f"r{k}"))
    assert list(m.registro)[-1].endswith("✓ r4") and \
        len(m.registro) == 3
    with pytest.raises(ValueError):
        m.procesar("otro", None)


def test_modelo_graba_csv(tmp_path):
    m = ModeloPanel()
    m.grabar(tmp_path / "p.csv")
    for k in range(4):
        m.procesar("medida", Medida(k, 20.0 + k))
    m.grabar(None)
    assert len((tmp_path / "p.csv").read_text().splitlines()) == 5
    assert decimal(3.14159, 3) == "3,142"


# ------------------------------------------------------------ puente
def test_puente_con_esp32_simulado_por_http():
    m = ModeloPanel()
    with simulado.HttpSimulada() as srv:
        p = Puente(lambda url: __import__("esp32pc").conectar(
            url, periodo=0.05))
        url = f"http://127.0.0.1:{srv.puerto}"
        p.conectar(m.empezar_conexion(url))
        assert esperar(p, m, lambda: m.n >= 3)
        assert m.estado == "conectado"
        p.enviar(m.orden("led", "1"))
        assert esperar(p, m, lambda: srv.placa.led and
                       any("✓ ok led 1" in r for r in m.registro))
        p.desconectar()
        assert esperar(p, m, lambda: m.estado == "desconectado")


def test_puente_fabrica_que_falla():
    def fabrica(url):
        raise RuntimeError("no hay ninguna placa ESP32 conectada")
    m, p = ModeloPanel(), Puente(fabrica)
    p.conectar(m.empezar_conexion("serie:auto"))
    assert esperar(p, m, lambda: m.estado == "error")
    p.enviar(None)                        # sin conexión: no revienta
    assert esperar(p, m, lambda: "no hay conexión" in m.registro[-1])


def test_puente_drena_por_tandas():
    p = Puente()
    for k in range(1200):
        p.eventos.put(("medida", Medida(k, 20.0)))
    assert len(p.drenar()) == 500 and len(p.drenar(1000)) == 700


# --------------------------------------------- humo de la ventana Qt
def test_ventana_qt_sin_pantalla():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    pytest.importorskip("PySide6")
    from PySide6.QtWidgets import QApplication
    from panel_qt import VentanaPanel
    app = QApplication.instance() or QApplication([])
    with simulado.HttpSimulada() as srv:
        p = Puente(lambda url: __import__("esp32pc").conectar(
            url, periodo=0.05))
        v = VentanaPanel(puente=p)
        v.url.setCurrentText(f"http://127.0.0.1:{srv.puerto}")
        v.conectar_o_no()
        fin = time.monotonic() + 5
        while v.modelo.n < 3 and time.monotonic() < fin:
            app.processEvents()           # el QTimer llama a tic()
            time.sleep(0.02)
        assert v.modelo.n >= 3
        assert v.temp.text().endswith("°C")
        assert v.boton.text() == "Desconectar"
        assert len(v.linea.get_xdata()) >= 3
        v.led.setChecked(True)            # la orden sale por el puente
        fin = time.monotonic() + 3
        while not srv.placa.led and time.monotonic() < fin:
            app.processEvents()
            time.sleep(0.02)
        assert srv.placa.led
        v.close()


# ----------------------------------------------------- ventana Tk
def test_ventana_tk_si_hay_pantalla():
    tk = pytest.importorskip("tkinter")
    try:
        raiz = tk.Tk()
    except tk.TclError:
        pytest.skip("sin pantalla para Tk")
    raiz.withdraw()                       # no aparece en la pantalla
    from panel_tk import PanelTk, puntos
    m = ModeloPanel()
    panel = PanelTk(raiz, modelo=m, puente=Puente())
    m.procesar("conectado", "x")
    for k in range(5):
        m.procesar("medida", Medida(k, 20.0 + k, t_pc=k))
    panel.tic()
    raiz.update()
    assert panel.temp.cget("text") == "24,00 °C"
    assert len(panel.lienzo.find_withtag("serie")) == 1
    raiz.destroy()
    p = puntos([-60, 0], [20, 21], 60)
    assert p[0] == 5 and p[2] > p[0] and p[3] < p[1]   # sube
