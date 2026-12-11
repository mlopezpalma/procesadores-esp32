"""Capítulo 72 (Generar código con IA): las cifras del experimento.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Lee, sin copiar ninguna cifra a mano:
  - investigacion/experimento-ia-resultados.json: lo que midió
    simulador/caso021_experimento_ia.py al compilar los 27 proyectos
    que generó un modelo pequeño (Claude Haiku) a partir de los
    prompts de los capítulos (2026-12-03);
  - calculos/cap72_revision.json: la revisión a mano del capítulo
    (categoría revisada de cada fallo y hallazgos en los que compilan).
El intervalo de confianza del 95 % es el de Wilson para una
proporción, con z = 1,96.
"""
import json
import math
from collections import Counter
from pathlib import Path

AQUI = Path(__file__).resolve().parent
LIBRO = AQUI.parents[1]
RES = json.loads((LIBRO / "investigacion" / "experimento-ia-resultados.json")
                 .read_text(encoding="utf-8"))
REV = json.loads((AQUI / "cap72_revision.json").read_text(encoding="utf-8"))
PROMPTS = json.loads((LIBRO / "investigacion" / "experimento-ia-prompts.json")
                     .read_text(encoding="utf-8"))


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


def pct(a, b, dec=0):
    return f"{num(100 * a / b, dec)} %"


def wilson(k, n, z=1.96):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - m, c + m


r = {}
filas = RES["resultados"]
n = len(filas)
ok = [f["id"] for f in filas if f["entornos"] and all(e["ok"]
                                                      for e in f["entornos"])]
mal = [f["id"] for f in filas if f["id"] not in ok]
assert len(ok) == RES["resumen"]["proyectos_que_compilan_entero"]
r["modelo"] = RES["modelo"].split(" (")[0]
r["n"] = f"{n}"
r["n_ok"] = f"{len(ok)}"
r["n_mal"] = f"{len(mal)}"
r["pct_ok"] = pct(len(ok), n)
lo, hi = wilson(len(ok), n)
r["ic_ok"] = f"{num(100 * lo, 0)} % y {num(100 * hi, 0)} %"
r["entornos"] = f"{RES['resumen']['entornos']}"
r["entornos_ok"] = f"{RES['resumen']['entornos_ok']}"
seg = [e["segundos"] for f in filas for e in f["entornos"]]
r["seg_medio"] = f"≈ {num(sum(seg) / len(seg), 0)} s"
r["seg_max"] = f"{num(max(seg), 1)} s"   # el máximo, sin redondear a la baja
r["capitulos"] = f"{len({p['capitulo'] for p in PROMPTS})}"
r["lista_ok"] = ", ".join(ok)
r["lista_mal"] = ", ".join(mal)

# --- categorías automáticas (primer error) -----------------------------
auto = Counter(e["categoria"] for f in filas for e in f["entornos"]
               if not e["ok"])
r["auto_simbolo"] = f"{auto['función o símbolo inexistente']}"
r["auto_biblioteca"] = f"{auto['biblioteca inexistente o versión que no existe']}"
r["auto_firma"] = f"{auto['tipos o firma incorrectos']}"
r["auto_otro"] = f"{auto['otro']}"
r["auto_secretos"] = f"{auto['cabecera de secretos que falta']}"

# --- revisión a mano ----------------------------------------------------
rev = Counter(v["revisada"] for v in REV["fallos"].values())
assert sum(rev.values()) == len(mal)
claves = {
    "rev_simbolo": "función, clase o miembro inexistente",
    "rev_cabecera": "cabecera o declaración que falta",
    "rev_dependencia": "dependencia mal declarada",
    "rev_nombres": "choque de nombres con la biblioteca estándar",
    "rev_config": "configuración del proyecto",
    "rev_firma": "tipos o firma incorrectos",
}
for k, v in claves.items():
    r[k] = f"{rev[v]}"
assert sum(rev[v] for v in claves.values()) == len(mal)
inventados = rev[claves["rev_simbolo"]] + rev[claves["rev_firma"]]
r["n_api_inventada"] = f"{inventados}"
r["pct_api_inventada"] = pct(inventados, len(mal))

# --- hallazgos en los que compilan --------------------------------------
orden = {"grave": 3, "media": 2, "leve": 1, None: 0}
peor = {}
for h in REV["hallazgos"]:
    peor[h["id"]] = max(peor.get(h["id"], 0), orden[h["gravedad"]])
assert sorted(peor) == sorted(ok), "la revisión debe cubrir los que compilan"
c = Counter(peor.values())
r["h_grave"] = f"{c[3]}"
r["h_media"] = f"{c[2]}"
r["h_leve"] = f"{c[1]}"
r["h_sano"] = f"{c[0]}"
r["pct_sano_ok"] = pct(c[0], len(ok))
r["pct_sano_27"] = pct(c[0], n)
r["pct_grave_ok"] = pct(c[3], len(ok))
r["sanos"] = ", ".join(sorted(k for k, v in peor.items() if v == 0))
r["graves"] = ", ".join(sorted(k for k, v in peor.items() if v == 3))
lo, hi = wilson(c[0], n)
r["ic_sano"] = f"{num(100 * lo, 0)} % y {num(100 * hi, 0)} %"
tipos = Counter(h["tipo"] for h in REV["hallazgos"]
                if h["gravedad"] in ("grave", "media"))
r["tipo_mas"] = tipos.most_common(1)[0][0]
r["tipo_mas_n"] = f"{tipos.most_common(1)[0][1]}"

# --- p07: la escala de dBFS -------------------------------------------
r["p07_db"] = f"{num(20 * math.log10(1 / math.sqrt(2)), 2)} dB".replace("-", "−")

# --- ejercicio: cuánto crece el intervalo con más prompts ----------------
for m in (100, 400):
    k = round(len(ok) / n * m)
    lo, hi = wilson(k, m)
    r[f"e_ic_{m}"] = f"{num(100 * lo, 0)} % y {num(100 * hi, 0)} %"
r["e_ancho_27"] = f"{num(100 * (wilson(len(ok), n)[1] - wilson(len(ok), n)[0]), 0)} puntos"

# --- ejercicio: prompts para que el límite inferior pase del 50 % --------
m = n
while wilson(round(len(ok) / n * m), m)[0] <= 0.5:
    m += 1
r["e_n_50"] = f"{m}"

# --- ejercicio: dos pasos del PI de p12 (kp 0,6; ki 40; dt 1 ms; e = 1)
kp, ki, dt, e = 0.6, 40.0, 0.001, 1.0
integ, orig = 0.0, []
for _ in range(2):                      # como el original
    orig.append(kp * e + ki * integ)
    integ += ki * e * dt
integ, corr = 0.0, []
for _ in range(2):                      # corregido: ki una sola vez
    corr.append(kp * e + integ)
    integ += ki * e * dt
for i in range(2):
    r[f"e_pi_orig_{i + 1}"] = f"{num(orig[i], 2)} V"
    r[f"e_pi_corr_{i + 1}"] = f"{num(corr[i], 2)} V"

# --- ejercicio: trama de p22 leída desde el byte 3 y desde el 4 --------
trama = bytes.fromhex("12161a185cc8ee38c1a4b008c314ca0a501405")
for ini in (3, 4):
    d = trama[ini:ini + 15]
    t = int.from_bytes(d[6:8], "little", signed=True) / 100
    h = int.from_bytes(d[8:10], "little") / 100
    mv = int.from_bytes(d[10:12], "little")
    r[f"e_p22_{ini}_t"] = f"{num(t, 2)} °C".replace("-", "−")
    r[f"e_p22_{ini}_h"] = f"{num(h, 2)} %"
    r[f"e_p22_{ini}_mv"] = f"{num(mv, 0)} mV"

print(json.dumps(r, ensure_ascii=False))
