"""Capítulo 50 — Matter.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap50.clave}.

Hipótesis y fuentes:
- Códigos de puesta en marcha: python/matter/onboarding.py, que sigue
  connectedhomeip (SetupPayload.h, Base38Encode.cpp,
  ManualSetupPayloadGenerator.cpp, Verhoeff10.cpp) y se prueba con
  sus vectores y los de la guía de chip-tool.
- Códigos de acceso prohibidos: Matter Core Specification 1.2,
  §5.1.7.1. Ventana de puesta en marcha de 15 min como máximo: la
  misma especificación, §5.1 (parámetro Commissioning Timeout de la
  orden OCW). Hipótesis: un intento de PASE por segundo.
- Partición matter.csv del núcleo 3.3.13: app0 de 0x300000 B.
- Tamaños compilados: evidencia-compilacion.json (los escribe
  simulador/caso021_compilar.py al compilar los proyectos 50*).
- Ventilador 50f, persiana 50h y termostato 50g: constantes de sus
  main.cpp (ARRANQUE = 30 %, 10 bits; RECORRIDO_MS = 20 000).
"""
import json
import math
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "python"))

from matter.onboarding import (BITS_TOTALES, PROHIBIDOS,  # noqa: E402
                               Carga, agrupar, base38, codigo_manual,
                               empaquetar, qr)


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x):
    return f"{x:,.0f}".replace(",", " ")


out = {}

# --- Códigos de prueba por defecto (0xF00, 20202021) ---
d = Carga(0xF00, 20202021, 0xFFF1, 0x8000)
out["qr_defecto"] = qr(d)
out["manual_defecto"] = codigo_manual(d)
out["manual_defecto_grupos"] = agrupar(codigo_manual(d))
out["manual_largo_8000"] = codigo_manual(d, largo=True)
# --- Los del proyecto 50a ---
a = Carga(0x494, 20251949, 0xFFF1, 0x8000)
out["disc_50a"] = str(0x494)
out["qr_50a"] = qr(a)
out["manual_50a"] = codigo_manual(a)
out["manual_50a_grupos"] = agrupar(codigo_manual(a))

# --- QR: bits, bytes y base38 ---
out["bits_qr"] = str(BITS_TOTALES)
out["bytes_qr"] = f"{BITS_TOTALES // 8} B"
n_sim = len(base38(empaquetar(d)))
out["simbolos_qr"] = str(n_sim)
out["largo_qr"] = str(3 + n_sim)
for n, k in ((1, 2), (2, 4), (3, 5)):
    out[f"cap38_{k}"] = miles(38 ** k)
    out[f"cap256_{n}"] = miles(256 ** n)
out["bits_simbolo"] = f"≈ {coma(math.log2(38), 2)} bits"
out["bits_reales"] = f"≈ {coma(BITS_TOTALES / n_sim, 2)} bits"
out["bytes_qr_hex"] = empaquetar(d).hex(" ").upper()

# --- Código manual: los trozos del de por defecto ---
corto = 0xF00 >> 8
out["disc_corto"] = str(corto)
out["trozo1"] = str((corto >> 2) | 0)
out["trozo2"] = f"{(20202021 & 0x3FFF) | ((corto & 3) << 14):05d}"
out["trozo3"] = f"{20202021 >> 14:04d}"
out["pin_bajo"] = str(20202021 & 0x3FFF)

# --- Seguridad del código de acceso ---
validos = 99999998 - len(PROHIBIDOS)
out["codigos_validos"] = miles(validos)
out["bits_codigo"] = f"≈ {coma(math.log2(validos), 1)} bits"
intentos = 15 * 60                       # 1 intento/s en 15 min
out["intentos_15min"] = miles(intentos)
out["p_acierto"] = f"≈ {coma(intentos / validos * 1e6, 0)} entre un millón"
out["p_verhoeff"] = "1 entre 10"

# --- Tamaño de los programas Matter frente a la partición ---
APP = 0x300000
out["app_matter"] = f"{miles(APP)} B ({coma(APP / 2**20, 0)} MiB)"
evid = AQUI.parent.parent / "evidencia-compilacion.json"
tam = {}
if evid.exists():
    for r in json.loads(evid.read_text())["resultados"]:
        if r["proyecto"] == "50a-bombilla" and r.get("flash"):
            tam[r["entorno"]] = r["flash"][0]
for env in ("esp32s3", "esp32c3", "esp32c6", "esp32c6-thread",
            "esp32h2"):
    clave = env.replace("-", "_")
    if env in tam:
        out[f"flash_{clave}"] = f"{coma(tam[env] / 2**20, 2)} MiB"
        out[f"libre_{clave}"] = f"{coma((1 - tam[env] / APP) * 100, 0)} %"
    else:
        out[f"flash_{clave}"] = "(pendiente de compilar)"
        out[f"libre_{clave}"] = "(pendiente de compilar)"

if tam:
    out["flash_min"] = f"{coma(min(tam.values()) / 2**20, 2)} MiB"
    out["flash_maxima"] = f"{coma(max(tam.values()) / 2**20, 2)} MiB"
else:
    out["flash_min"] = out["flash_maxima"] = "(pendiente de compilar)"
out["app_defecto"] = f"{coma(0x140000 / 2**20, 2)} MiB"

# --- Ventilador 50f: porcentaje -> ciclo de PWM de 10 bits ---


def ciclo(p, arranque=30, bits=10):
    if p == 0:
        return 0
    util = arranque + (100 - arranque) * p // 100
    return util * ((1 << bits) - 1) // 100


for p in (1, 50, 100):
    out[f"ciclo_{p}"] = f"{ciclo(p)}/1023"
out["pwm_periodo"] = f"{coma(1e6 / 25000, 0)} µs"

# --- Atributos con unidades: centésimas ---
out["t_raw"] = str(round(21.5 * 100))
out["hr_raw"] = str(int(45.678 * 100))
out["t_neg_raw"] = str(round(-5.25 * 100))
out["t_min"] = f"{coma(-32767 / 100, 2)} °C"   # int16, 0x8000 = nulo

# --- Persiana 50h ---
out["persiana_50"] = f"{coma(0.5 * 20000 / 1000, 0)} s"
out["persiana_pct_s"] = f"{coma(100 / 20, 0)} % por segundo"

# --- Ejercicios ---
e = Carga(2000, 31415926, 0xFFF1, 0x8001)
out["e_qr"] = qr(e)
out["e_manual"] = codigo_manual(e)
out["e_disc_corto"] = str(2000 >> 8)
out["e_largo"] = codigo_manual(e, largo=True)
out["e_ciclo_25"] = f"{ciclo(25)}/1023"
out["e_ciclo_25_pct"] = f"{coma(ciclo(25) / 1023 * 100, 1)} %"
out["e_persiana_30_80"] = f"{coma((80 - 30) / 100 * 20000 / 1000, 0)} s"
out["e_raw_neg"] = str(round(-12.34 * 100))
out["e_bytes"] = empaquetar(e).hex(" ").upper()
out["e_p10"] = f"≈ {coma(10 * 15 * 60 / validos * 1e4, 1)} entre diez mil"
out["e_intentos10"] = miles(10 * 15 * 60)
out["e_real50"] = f"≈ {coma(10 / 22 * 100, 1)} %"
c2 = 2000 >> 8
out["e_trozo1"] = str(c2 >> 2)
out["e_trozo2"] = f"{(31415926 & 0x3FFF) | ((c2 & 3) << 14):05d}"
out["e_trozo3"] = f"{31415926 >> 14:04d}"

print(json.dumps(out, ensure_ascii=False, indent=1))
