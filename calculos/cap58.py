"""Capítulo 58 (aplicaciones de escritorio): ritmo de la vista y
lo medido al empaquetar el panel con PyInstaller.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos:
  - panel_qt.py y panel_tk.py: temporizador de 100 ms; drenar() saca
    como mucho 500 eventos por llamada (panel_puente.py);
  - SerieTemporal de 60 s (esp32pc/grafica.py);
  - medidas-empaquetado-linux*.json: lo escribe apps/panel/
    empaquetar.py al construir en el PC de la editorial (Linux
    x86-64, Python 3.10, PyInstaller 6.22.3, PySide6 6.12.1).
"""
import json
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "apps" / "panel"


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {"refresco_hz": "10", "eventos_max_s": num(500 / 0.1, 0)}
for periodo_ms in (1000, 50):
    r[f"puntos_{periodo_ms}"] = num(60 / (periodo_ms / 1000), 0)
for nombre, clave in (("linux", "qt"), ("linux-tk", "tk"),
                      ("linux-tk-1", "tk1")):
    d = json.loads((APP / f"medidas-empaquetado-{nombre}.json")
                   .read_text(encoding="utf-8"))
    r[f"{clave}_mb"] = f"{num(d['tamano_mb'], 0)} MB"
    r[f"{clave}_s_empaquetar"] = f"{num(d['segundos_empaquetado'], 0)} s"
    r[f"{clave}_s_humo"] = f"{num(d['segundos_arranque_humo'], 1)} s"
    r[f"{clave}_humo"] = "sí" if d["humo_ok"] else "no"
# ---- ejercicios
r["e3_eventos_s"] = num(500 / 1.0, 0)
r["e4_puntos"] = num(60 / 0.005, 0)
r["e4_historia_s"] = f"{num(10000 * 0.005, 0)} s"
qt = json.loads((APP / "medidas-empaquetado-linux.json").read_text())
r["e10_total_gb"] = f"≈ {num(30 * qt['tamano_mb'] / 1024, 1)} GB"
print(json.dumps(r, ensure_ascii=False))
