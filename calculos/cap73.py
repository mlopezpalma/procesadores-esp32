"""Capítulo 73 — Estación meteorológica: números del texto.

Datos con fuente (no calculados):
- SCD4x, hoja de datos v1.5 (Sensirion, julio de 2023), tabla 4:
  corriente media a 3,3 V con medida periódica cada 5 s, 15 mA;
  periódica de bajo consumo cada 30 s, 3,2 mA; disparo único cada
  5 min (solo SCD41), 0,45 mA; picos de 175 mA. Tabla 1: precisión
  del SCD41 ±(50 ppm + 2,5 %) de 400 a 1000 ppm. Apartado 3.10:
  measure_single_shot tarda 5000 ms como máximo.
- BH1750FVI, Technical Note rev. D (ROHM): 120 µA midiendo, 0,01 µA
  apagado; 120 ms (H) típicos y 180 ms máximos; lx = cuentas/1,2 con
  MTreg = 69.
- BME280 (Bosch, BST-BME280-DS001 rev. 1.24, apartado 3.5.1): modo
  forzado una vez por minuto, 0,16 µA de media.
- GDEY029T94 (cap38.py): 3,0 mA refrescando, 20 µA apagado con la RAM.
- Deep sleep de cada chip: investigacion/variantes.json.
HIPÓTESIS (las del capítulo de bajo consumo, cap09.py, salvo las
marcadas): batería LiPo de 1000 mAh, el 80 % aprovechable, 2 % de
autodescarga al mes; regulador de 5 µA; arranque y sensores 0,25 s a
30 mA; WiFi con DHCP y búsqueda de canal 1,5 s a 100 mA. NUEVAS:
WiFi «rápida» (IP fija, canal y BSSID guardados) 0,5 s a 100 mA;
celda 18650 de 3000 mAh; refresco medio del panel 0,75 s (uno
completo de 3 s cada 6, como en el capítulo 38) con la CPU esperando
a 30 mA; el SCD41 gasta por disparo lo que da la tabla 4 para uno
cada 5 min (0,45 mA · 300 s), sin contar su reposo. Todas, pendientes
de medir en placa.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "python"))
from estacion.presupuesto import Ciclo, Fase, autonomia_h, periodo_minimo  # noqa: E402,E501
from ha.psicrometria import punto_rocio  # noqa: E402
from series import dimensionado as D  # noqa: E402

VAR = {d["variante"]: d for d in json.loads(
    (REPO.parent / "investigacion" / "variantes.json").read_text(
        encoding="utf-8"))}
R = {}


def coma(x, dec=1):
    t = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    t = t if abs(x) >= 10000 else t.replace(" ", "")
    return t.replace("-", "−")


def dias(h):
    return "≈ " + coma(h / 24, 0) + " días"


def ma_o_ua(i_ma):
    return "≈ " + (coma(i_ma, 2) + " mA" if i_ma >= 1
                   else coma(i_ma * 1000, 0) + " µA")


# --- Datos y supuestos -----------------------------------------------------
PERIODO = 300.0
LIPO, PILA18650, UTIL, AUTO = 1000.0, 3000.0, 0.8, 0.02
I_REG, I_PANEL_OFF, I_BME, I_BH_OFF = 5.0, 20.0, 0.16, 0.01   # µA
SCD = {"scd40": 15000.0, "scd40lp": 3200.0, "scd41": 450.0, "no": 0.0}
R_DIV = 1e6                       # cada resistencia del divisor
V_MAX = 4.2                       # LiPo cargada (V)
I_DIV = V_MAX / (2 * R_DIV) * 1e6  # µA
T_REF = (3.0 + 5 * 0.3) / 6
ARRANQUE = Fase("arranque y sensores", 0.25, 30.0)
WIFI = {"normal": Fase("WiFi y MQTT", 1.5, 100.0),
        "rapida": Fase("WiFi y MQTT", 0.5, 100.0)}
PANEL = Fase("refresco del panel", T_REF, 30.0 + 3.0)

for k, v in (("periodo", f"{PERIODO / 60:.0f} min"),
             ("lipo", coma(LIPO, 0) + " mAh"),
             ("p18650", coma(PILA18650, 0) + " mAh"),
             ("util", coma(UTIL * 100, 0) + " %"),
             ("auto", coma(AUTO * 100, 0) + " % al mes"),
             ("ireg", coma(I_REG, 0) + " µA"),
             ("t_arr", coma(ARRANQUE.segundos, 2) + " s"),
             ("i_arr", coma(ARRANQUE.ma, 0) + " mA"),
             ("t_wifi_normal", coma(WIFI["normal"].segundos, 1) + " s"),
             ("t_wifi_rapida", coma(WIFI["rapida"].segundos, 1) + " s"),
             ("i_wifi", coma(WIFI["normal"].ma, 0) + " mA"),
             ("t_ref", coma(T_REF, 2) + " s"),
             ("i_ref", coma(PANEL.ma, 0) + " mA"),
             ("i_scd40", coma(SCD["scd40"] / 1000, 0) + " mA"),
             ("i_scd40lp", coma(SCD["scd40lp"] / 1000, 1) + " mA"),
             ("i_scd41", coma(SCD["scd41"] / 1000, 2) + " mA")):
    R["h_" + k] = v


def ciclo(chip="ESP32-C3", co2="scd41", wifi="rapida", panel=True,
          periodo=PERIODO):
    fases = [ARRANQUE, WIFI[wifi]] + ([PANEL] if panel else [])
    # SCD41: un disparo por despertar; su carga por disparo es la de la
    # hoja (0,45 mA durante 300 s). SUPUESTO: el reposo entre disparos
    # es despreciable frente a ella (la tabla 4 no lo da).
    i_co2 = SCD[co2] * 300 / periodo if co2 == "scd41" else SCD[co2]
    continuas = {"CO₂": i_co2, "divisor": I_DIV}
    sueno = {"chip dormido": VAR[chip]["deep_sleep"]["valor"],
             "regulador": I_REG, "panel apagado": I_PANEL_OFF,
             "BME280 y BH1750": I_BME + I_BH_OFF}
    if not panel:                   # sin pantalla tampoco hay su reposo
        del sueno["panel apagado"]
    return Ciclo(periodo, fases, continuas, sueno)


# --- Escenarios (ESP32-C3) ---------------------------------------------------
ESC = {"a": ("scd40", "normal"), "b": ("scd40lp", "normal"),
       "c": ("scd41", "normal"), "d": ("scd41", "rapida"),
       "e": ("no", "rapida")}
for k, (co2, wifi) in ESC.items():
    c = ciclo(co2=co2, wifi=wifi)
    im = c.corriente_media_ma()
    R[f"im_{k}"] = ma_o_ua(im)
    R[f"lipo_{k}"] = dias(autonomia_h(im, LIPO, UTIL, AUTO))
    R[f"p18_{k}"] = dias(autonomia_h(im, PILA18650, UTIL, AUTO))

# Desglose del diseño elegido (d)
d = ciclo()
q = d.cargas()
tot = d.carga_total()
R["q_total"] = "≈ " + coma(tot, 0) + " mA·s"
R["t_activo"] = coma(d.t_activo, 2) + " s"
NOMBRES = {"arranque y sensores": "arr", "WiFi y MQTT": "wifi",
           "refresco del panel": "panel", "CO₂": "co2",
           "divisor": "div", "chip dormido": "chip",
           "regulador": "reg", "panel apagado": "paneloff",
           "BME280 y BH1750": "sens"}
for nombre, v in q.items():
    k = NOMBRES[nombre]
    R[f"q_{k}"] = "≈ " + coma(v, 1 if v < 10 else 0) + " mA·s"
    R[f"pct_{k}"] = "≈ " + coma(100 * v / tot, 0 if v / tot > .1
                                else 1) + " %"
im_d = d.corriente_media_ma()
R["im_d_ua"] = "≈ " + coma(im_d * 1000, 0) + " µA"
R["dias_sin_auto_18650"] = dias(autonomia_h(im_d, PILA18650, UTIL))
R["autodesc_ua"] = "≈ " + coma(AUTO * PILA18650 / 720 * 1000, 0) + " µA"
# Requisito: 100 días con la 18650
REQ_DIAS = 100
R["req_dias"] = f"{REQ_DIAS} días"
h_d = autonomia_h(im_d, PILA18650, UTIL, AUTO)
R["req_margen"] = "≈ " + coma(100 * (h_d / 24 / REQ_DIAS - 1), 0) + " %"

# Por chip (escenario d, 18650)
for chip, sig in (("ESP32", "e32"), ("ESP32-S2", "s2"), ("ESP32-S3", "s3"),
                  ("ESP32-C3", "c3"), ("ESP32-C6", "c6")):
    im = ciclo(chip=chip).corriente_media_ma()
    R[f"ds_{sig}"] = f"{VAR[chip]['deep_sleep']['valor']} µA"
    R[f"chip_im_{sig}"] = "≈ " + coma(im * 1000, 0) + " µA"
    R[f"chip_p18_{sig}"] = dias(autonomia_h(im, PILA18650, UTIL, AUTO))

# Sin el SCD41, ¿cada cuánto se puede despertar y durar REQ_DIAS?
sin = ciclo(co2="no")
i_obj = PILA18650 * UTIL / (REQ_DIAS * 24) - AUTO * PILA18650 / 720
R["i_obj"] = "≈ " + coma(i_obj * 1000, 0) + " µA"
t_min = periodo_minimo(sin.fases, sin.continuas_ua, sin.sueno_ua, i_obj)
R["t_min_sin_co2"] = "≈ " + coma(t_min, 0) + " s"
# Con el SCD41 de fondo: el periodo es libre, pero el SCD41 gasta su parte
R["q_disparo"] = "≈ " + coma(SCD["scd41"] * 300 / 1000, 0) + " mA·s"
R["frac_scd41"] = "≈ " + coma(100 * SCD["scd41"] / 1000 / im_d, 0) + " %"

# --- Divisor de la batería ---------------------------------------------------
R["i_div_1m"] = "≈ " + coma(I_DIV, 1) + " µA"
R["i_div_100k"] = "≈ " + coma(V_MAX / 2e5 * 1e6, 0) + " µA"
R["pct_div_100k"] = "≈ " + coma(100 * V_MAX / 2e5 * 1000 / im_d, 0) + " %"
R["tau_div"] = "≈ " + coma(R_DIV / 2 * 100e-9 * 1000, 0) + " ms"
R["r_th"] = "≈ " + coma(R_DIV / 2 / 1000, 0) + " kΩ"
R["v_adc_max"] = coma(V_MAX / 2, 2) + " V"
R["v_adc_min"] = coma(3.0 / 2, 2) + " V"

# --- Luz: BH1750 y MTreg -------------------------------------------------------
for mt in (69, 31, 254):
    R[f"lux_max_{mt}"] = "≈ " + coma(65535 / 1.2 * 69 / mt, 0) + " lx"
    R[f"lux_res_{mt}"] = "≈ " + coma(69 / mt / 1.2, 2) + " lx"
R["t_bh_31"] = "≈ " + coma(120 * 31 / 69, 0) + " ms"

# --- SCD41: precisión ----------------------------------------------------------
for ppm in (420, 800, 1000):
    R[f"scd41_err_{ppm}"] = "±" + coma(50 + 0.025 * ppm, 0) + " ppm"
R["scd40_err_1000"] = "±" + coma(50 + 0.05 * 1000, 0) + " ppm"
R["t_single"] = "5 s"
R["carga_espera_scd"] = "≈ " + coma(5 * 30, 0) + " mA·s"
R["pct_espera_scd"] = "≈ " + coma(100 * 5 * 30 / tot, 0) + " %"

# --- Home Assistant e InfluxDB ---------------------------------------------------
R["expire_after"] = f"{int(3 * PERIODO)} s"
CAMPOS = 10                                  # 9 del JSON + rocío
R["valores_dia"] = coma(D.puntos_dia(1, PERIODO, CAMPOS), 0)
for b in (1, 3):
    R[f"disco_{b}b"] = "≈ " + coma(D.disco(1, PERIODO, CAMPOS, b, 365)
                                   / 1e6, 1) + " MB"
R["rocio_ej"] = "≈ " + coma(punto_rocio(21.5, 48.2), 1) + " °C"
R["rocio_ext"] = "≈ " + coma(punto_rocio(8.0, 90.0), 1) + " °C"

# --- Ejercicios -------------------------------------------------------------------
# 3. Periodo de 10 min con el SCD41 aún cada 5 (ASC): ¿cuánto se gana?
im10 = ciclo(periodo=600).corriente_media_ma()
R["e3_im"] = "≈ " + coma(im10 * 1000, 0) + " µA"
R["e3_dias"] = dias(autonomia_h(im10, PILA18650, UTIL, AUTO))
# 4. Sin panel: sin su refresco ni su consumo apagado
imsp = ciclo(panel=False).corriente_media_ma()
R["e4_im"] = "≈ " + coma(imsp * 1000, 0) + " µA"
R["e4_dias"] = dias(autonomia_h(imsp, PILA18650, UTIL, AUTO))
R["e4_gana"] = dias(autonomia_h(imsp, PILA18650, UTIL, AUTO)
                    - autonomia_h(im_d, PILA18650, UTIL, AUTO))
# 5. Panel solar: carga diaria a reponer y horas de sol equivalentes
q_dia = im_d * 24                            # mAh/día
R["e5_mah_dia"] = "≈ " + coma(q_dia, 1) + " mAh"
R["e5_h_sol"] = "≈ " + coma(q_dia / 0.7 / 100 * 60, 0) + " min"
# 6. Esperar al SCD41 despierto 5 s en cada ciclo
espera = Ciclo(PERIODO, d.fases + [Fase("esperar al SCD41", 5, 30)],
               d.continuas_ua, d.sueno_ua)
ime = espera.corriente_media_ma()
R["e6_im"] = "≈ " + coma(ime * 1000, 0) + " µA"
R["e6_dias"] = dias(autonomia_h(ime, PILA18650, UTIL, AUTO))
# 7. Tensión del ADC con 3,0 V en la batería y error del ADC de ±10 mV
R["e7_err_bat"] = "±" + coma(2 * 10, 0) + " mV"
# 8. Despertar en dos fases (5 s dormido entre pedir y leer)
dos = Ciclo(PERIODO, d.fases + [Fase("segundo arranque", 0.05, 30)],
            d.continuas_ua, d.sueno_ua)
R["e8_extra"] = "≈ " + coma(0.05 * 30, 1) + " mA·s"
R["e8_dias"] = dias(autonomia_h(dos.corriente_media_ma(), PILA18650,
                                UTIL, AUTO))
# 10. 50 estaciones a InfluxDB: valores al año
R["e10_valores_anio"] = "≈ " + coma(
    D.puntos_dia(50, PERIODO, CAMPOS) * 365 / 1e6, 1) + " millones"
R["e10_disco_3b"] = "≈ " + coma(
    D.disco(50, PERIODO, CAMPOS, 3, 365) / 1e6, 0) + " MB"
# 11. WiFi lento (3 s) porque falla el canal guardado una vez de cada 10
fallo = Ciclo(PERIODO, [ARRANQUE, Fase("WiFi y MQTT", 0.9 * 0.5 + 0.1
                                       * (0.5 + 1.5), 100), PANEL],
              d.continuas_ua, d.sueno_ua)
R["e11_t_medio"] = coma(0.9 * 0.5 + 0.1 * 2.0, 2) + " s"
R["e11_dias"] = dias(autonomia_h(fallo.corriente_media_ma(), PILA18650,
                                 UTIL, AUTO))

# 1. Refresco: CPU y panel
R["e1_cpu"] = "≈ " + coma(T_REF * 30, 1) + " mA·s"
R["e1_panel"] = "≈ " + coma(T_REF * 3, 2) + " mA·s"
# 12. Comprobación: el periodo mínimo da la corriente objetivo
R["e12_comprueba"] = "≈ " + coma(ciclo(co2="no", periodo=t_min)
                                 .corriente_media_ma() * 1000, 0) + " µA"
# 14. Esperar al panel en light sleep a 1 mA en lugar de 30 mA
R["e14_ahorro"] = "≈ " + coma(T_REF * (30 - 1), 1) + " mA·s"
R["e14_dias"] = dias(autonomia_h((tot - T_REF * 29) / PERIODO, PILA18650,
                                 UTIL, AUTO))

print(json.dumps(R, ensure_ascii=False, indent=1))
