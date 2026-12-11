"""Capítulo 60 — Infraestructura: cuentas del texto.

1) Registro de Docker: tope de disco por contenedor con la opción
   max-size × max-file de infra/base/compose.yaml.
2) Copias: cuántas guarda la rotación 7/4/6 tras un año de copias
   diarias (lo cuenta python/infra/rotacion.py, no se supone).
3) Last will: el broker declara muerta una placa tras 1,5 veces su
   keep alive sin oír nada (MQTT 3.1.1, sección 3.1.2.10).
4) WireGuard: paquetes de keepalive al día con PersistentKeepalive
   de 25 s (página de manual de wg).
"""
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))
from infra.rotacion import conservar  # noqa: E402

R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return t if abs(x) >= 10000 else t.replace(" ", "")


# --- 1. Registro de Docker --------------------------------------------
base = yaml.safe_load((REPO / "infra" / "base" / "compose.yaml")
                      .read_text(encoding="utf-8"))
op = base["services"]["mosquitto"]["logging"]["options"]
mb = int(re.match(r"(\d+)m", op["max-size"]).group(1))
R["registro_mb"] = f"{mb * int(op['max-file'])} MB"

# --- 2. Copias tras un año ----------------------------------------------
t0 = datetime(2026, 12, 3, 3, 0)
diarias = [f"grafana-{t0 - timedelta(days=d):%Y%m%d-%H%M}.tgz"
           for d in range(365)]
q = conservar(diarias)
R["copias_anio"] = str(len(q))
mas_vieja = min(datetime.strptime(n[8:21], "%Y%m%d-%H%M") for n in q)
R["copias_dias_atras"] = str((t0 - mas_vieja).days)
# Hipótesis: 50 MB por copia de InfluxDB (mídelo con du -sh).
R["copias_mb_50"] = coma(len(q) * 50, 0) + " MB"

# --- 3. Last will -------------------------------------------------------
keep = 15                                   # s, proyecto 59b
R["lwt_s"] = coma(1.5 * keep, 1) + " s"

# --- 4. WireGuard ---------------------------------------------------------
R["wg_paquetes_dia"] = coma(86400 / 25, 0)

# --- 5. Soluciones de los ejercicios ------------------------------------
R["e4_tope"] = f"{4 * mb * int(op['max-file'])} MB"
R["e4_sin_limite"] = coma(4 * 2 * 365, 0) + " MB"
for d in (10, 40):
    q = conservar(diarias[:d])
    R[f"e6_{d}"] = str(len(q))
bytes_ka = 32 + 28                          # supuestos del enunciado
R["e8_bytes_mes"] = "≈ " + coma(bytes_ka * 86400 / 25 * 30 / 1e6, 1) + \
    " MB"
R["e8_bytes_mes_60"] = "≈ " + coma(bytes_ka * 86400 / 60 * 30 / 1e6,
                                   1) + " MB"

print(json.dumps(R, ensure_ascii=False))
