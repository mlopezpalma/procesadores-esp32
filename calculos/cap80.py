"""Capítulo 80 — Seguridad: números calculados.

Fuentes de los datos (no calculados):
- Núcleo Arduino-ESP32 3.3.13, libraries/Update/src/Updater.cpp: firma rellenada a 512 B; tools/bin_signing.py.
- ESP-IDF 5.5 «Secure Boot v2» (ESP32-S3): bloque de firma de 1216 B, sector de firma de 4 KB, hasta 3 claves.
- nvs_flash.h de ESP-IDF 5.5.6: NVS_KEY_SIZE = 32 (AES-256), dos claves (cifrado y tweak); nvs.h: claves de 15 caracteres.
- infra/certificados.sh: CA de 3650 días, certificados de 825 días.
- Reglamento (UE) 2024/2847 (CRA), art. 71: se aplica desde el 11-12-2027; art. 14, desde el 11-09-2026;
  art. 14: aviso en 24 h y notificación en 72 h; art. 13(8): soporte de al menos 5 años.
- evidencia-compilacion.json: tamaño de 80b; seguridad/auditar.py: auditoría de los proyectos del repositorio.
SUPUESTO (marcado en el texto): un atacante que prueba 10⁶ contraseñas WPA2 por segundo.
Imprime un único JSON {clave: texto ya formateado}.
"""
import datetime as dt
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LIBRO = AQUI.parents[1]
sys.path.insert(0, str(AQUI.parent / "python"))
from seguridad import auditar as A  # noqa: E402


def es(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def ent(x):
    return es(x, 0)


def cient(x, dec=1):
    m, e = f"{x:.{dec}e}".split("e")
    return f"{m.replace('.', ',')} · 10{''.join('⁰¹²³⁴⁵⁶⁷⁸⁹'[int(c)] if c.isdigit() else '⁻' for c in str(int(e)))}"


r = {}
# --- firma de la OTA ---
FIRMA = 512
r["firma_relleno"] = ent(FIRMA) + " B"
r["der_max"] = ent(2 + 2 * (2 + 33)) + " B"   # SEQUENCE + dos INTEGER de hasta 33 B
ev = json.loads((LIBRO / "evidencia-compilacion.json").read_text())
f79b = next(x for x in ev["resultados"] if x["proyecto"] == "80b-ota-firmada" and x["entorno"] == "esp32")
r["app79b"] = ent(f79b["flash"][0]) + " B"
r["firma_pct"] = "≈ " + es(100 * FIRMA / f79b["flash"][0], 2) + " %"
r["sb_bloque"] = ent(1216) + " B"
r["sb_sector"] = "4 KB"
# --- NVS cifrado ---
r["nvs_claves_bytes"] = ent(2 * 32) + " B"
r["nvs_bits"] = ent(32 * 8) + " bits"
r["linea_max"] = ent(len("PON ") + 15 + 1 + 2 * 256) + " caracteres"
r["buf_linea"] = ent(2 * 256 + 32) + " B"
# --- contraseñas (hipótesis de 10⁶ intentos/s) ---
RITMO = 1e6
for nombre, alfabeto, n in (("min8", 26, 8), ("alf12", 62, 12)):
    total = alfabeto ** n
    s = total / RITMO
    r[f"pw_{nombre}_n"] = cient(total)
    if s < 86400 * 365:
        r[f"pw_{nombre}_t"] = "≈ " + es(s / 86400, 1) + " días"
    else:
        r[f"pw_{nombre}_t"] = "≈ " + cient(s / (86400 * 365.25)) + " años"
r["pw_ritmo"] = cient(RITMO, 0) + " por segundo"
for nombre, alfabeto, n in (("dig10", 10, 10), ("alf10", 62, 10)):
    total = alfabeto ** n
    seg = total / RITMO
    r[f"e7_{nombre}_n"] = cient(total)
    r[f"e7_{nombre}_t"] = ("≈ " + es(seg / 3600, 1) + " horas") if seg < 86400 * 365 else \
        ("≈ " + cient(seg / (86400 * 365.25)) + " años")
r["e8_firmado"] = ent(f79b["flash"][0] + FIRMA) + " B"
r["e8_relleno"] = ent(FIRMA - 71) + " B"
r["e11_fin_soporte"] = "diciembre de " + str(2027 + 5)
# --- certificados y hora ---
r["cert_anios"] = "≈ " + es(825 / 365.25, 1) + " años"
r["ca_anios"] = "≈ " + es(3650 / 365.25, 0) + " años"
r["hora_min"] = dt.datetime.fromtimestamp(1_700_000_000, dt.timezone.utc).strftime("%d-%m-%Y")
# --- CRA ---
hoy = dt.date(2026, 12, 3)
r["cra_dias_aplicacion"] = ent((dt.date(2027, 12, 11) - hoy).days) + " días"
r["cra_dias_avisos"] = ent((hoy - dt.date(2026, 9, 11)).days) + " días"
# --- auditoría ---
res = A.auditar()
s = A.resumen(res)
for k, v in s.items():
    r[f"aud_{k}"] = ent(v)
r["aud_pct_red"] = "≈ " + es(100 * s["con_red"] / s["proyectos"], 0) + " %"
r["aud_pct_s5"] = "≈ " + es(100 * s["S5"] / max(s["con_red"], 1), 0) + " %"
fallan = sorted(x.proyecto for x in res if x.fallos)
r["aud_con_fallos"] = ", ".join(f"`{p}`" for p in fallan) or "ninguno"
print(json.dumps(r, ensure_ascii=False, indent=1))
