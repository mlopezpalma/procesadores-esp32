"""Figura 76 — Autonomía del nodo frente al periodo de despertar.

Modelo de registrador.presupuesto (ciclo del capítulo 73 más los envíos del día: un latido por
hora y dos mensajes por anomalía, dos anomalías al día), con 1000 mAh al 80 % y autodescarga del
2 % al mes. Tres curvas: muestreo de 1 s con la CPU despierta, de 0,5 s, y de 1 s con la CPU a
2 mA (supuesto: dormida entre muestras). Salida: png/76-autonomia.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))
from estacion.presupuesto import Ciclo, Fase, autonomia_h  # noqa: E402
from registrador import presupuesto as P  # noqa: E402

H = P.H


def dias(periodo, t_mues=1.024, i_mues=None):
    fases = [Fase("arranque", H.t_arranque_s, H.i_cpu_ma),
             Fase("muestreo", t_mues, (i_mues or H.i_cpu_ma) + H.i_acel_ma),
             Fase("análisis", H.t_analisis_s * t_mues / 1.024, H.i_cpu_ma)]
    c = Ciclo(periodo, fases, {"divisor": H.ua_divisor},
              {"chip": H.ua_sueno_chip, "regulador": H.ua_regulador,
               "sensor": H.ua_sensor_dormido})
    envios = P.envios_dia_eventos(periodo, max(1, int(3600 / periodo)), 2)
    i = c.corriente_media_ma() + envios * P.carga_envio_mas(20) / 86400
    return autonomia_h(i, 1000, 0.8, 0.02) / 24


periodos = list(range(15, 1801, 15))
plt.rcParams.update({"font.size": 7.5, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(4.7, 2.6))
for nombre, kw, estilo, gris in (("1 s, CPU despierta", {}, "-", "0"),
                                 ("0,5 s, CPU despierta", {"t_mues": 0.512}, "--", "0.35"),
                                 ("1 s, CPU a 2 mA (supuesto)", {"i_mues": 2.0}, ":", "0.5")):
    ax.plot([t / 60 for t in periodos], [dias(t, **kw) for t in periodos], estilo, color=gris,
            lw=1.3, label=nombre)
ax.axhline(365, color="0.7", lw=0.7)
ax.text(29.5, 380, "un año", ha="right", fontsize=7)
ax.axvline(1, color="0.75", lw=0.7)
ax.text(1.3, 40, "1 min", fontsize=7)
ax.set_xlabel("periodo entre despertares (min)")
ax.set_ylabel("autonomía (días)")
ax.set_xlim(0, 30)
ax.set_ylim(0, None)
ax.legend(frameon=False, fontsize=7, loc="lower right")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
fig.savefig(AQUI / "png" / "77-autonomia.png", dpi=300)
print("png/76-autonomia.png")
