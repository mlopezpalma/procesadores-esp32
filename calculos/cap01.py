"""Capítulo 1 — Qué es un procesador digital: números calculados.

Imprime un único JSON {clave: texto ya formateado} que el maquetador
sustituye como {=cap01.clave}. Las frecuencias máximas y el consumo en
deep sleep se leen de investigacion/variantes.json; el resto son
hipótesis declaradas en el capítulo (corriente activa supuesta,
batería de 1000 mAh, ciclo de trabajo).
"""
import json
import math
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
V = {d["variante"]: d for d in json.loads(
    (RAIZ / "investigacion" / "variantes.json").read_text("utf-8"))}


def num(x, dec=2):
    return f"{x:.{dec}f}".replace(".", ",")


def ap(x, dec=2):
    """Número con coma y «≈ » delante solo si se ha redondeado."""
    signo = "" if math.isclose(round(x, dec), x, rel_tol=1e-12) else "≈ "
    return signo + num(x, dec)


def miles(x):
    return f"{int(round(x)):,}".replace(",", " ")


R = {}
# Periodo de reloj de cada frecuencia máxima
for chip, clave in (("ESP32", "esp32"), ("ESP32-C3", "c3"),
                    ("ESP32-H2", "h2")):
    f = V[chip]["frecuencia_max"]["valor"] * 1e6
    R[f"periodo_{clave}"] = f"{ap(1e9 / f)} ns"
# Distancia que recorre la luz en el vacío durante un ciclo a 240 MHz
f240 = V["ESP32"]["frecuencia_max"]["valor"] * 1e6
R["luz_ciclo"] = f"{ap(299792458 / f240)} m"
# Contador de ciclos de 32 bit: tiempo hasta desbordar a 240 MHz
R["desborde_ciclos"] = f"{ap(2**32 / f240, 1)} s"
# Espacio de direcciones de 32 bit
R["espacio_32"] = f"{miles(2**32)} bytes (4 GiB)"
# Potencia dinámica P = a·C·V²·f: bajar de 240 a 80 MHz con V fija
R["p_80_240"] = ap(80 / 240)
R["t_80_240"] = num(240 / 80, 0)
# Batería de 1000 mAh solo en deep sleep (ESP32-C3)
i_sueno_ua = V["ESP32-C3"]["deep_sleep"]["valor"]
horas = 1000 / (i_sueno_ua / 1000)
R["i_sueno_c3"] = f"{i_sueno_ua} µA"
R["bateria_sueno_h"] = f"{miles(horas)} h"
R["bateria_sueno_anios"] = f"{ap(horas / 8766, 1)} años"
# Ciclo de trabajo: 1 s despierto (50 mA supuestos) cada 10 min
i_act_ma, t_act, periodo = 50, 1, 600
d = t_act / periodo
i_media_ma = i_act_ma * d + (i_sueno_ua / 1000) * (1 - d)
R["ciclo_trabajo"] = f"{ap(100 * d, 2)} %"
R["i_media"] = f"{ap(i_media_ma * 1000, 0)} µA"
R["parte_activa"] = f"{ap(100 * i_act_ma * d / i_media_ma, 0)} %"
horas_ct = 1000 / i_media_ma
R["bateria_ct_dias"] = f"≈ {miles(horas_ct / 24)} días"
# ADC de 12 bit con fondo de escala supuesto de 3,3 V
R["adc_niveles"] = miles(2**12)
R["adc_lsb"] = f"{ap(3.3 / 2**12 * 1000)} mV"
# Ejercicio: ciclos que caben en 1 ms a 160 MHz
R["ciclos_ms_160"] = miles(160e6 * 1e-3)
# Ejercicio: tiempo de 1 millón de instrucciones a 1 instr./ciclo
R["millon_240"] = f"{ap(1e6 / f240 * 1e3)} ms"
R["millon_96"] = f"{ap(1e6 / (V['ESP32-H2']['frecuencia_max']['valor'] * 1e6) * 1e3)} ms"
# Ejercicio: RAM para 1 s de audio a 16 kHz y 16 bit
R["audio_1s"] = f"{miles(16000 * 2)} bytes (≈ {num(16000 * 2 / 1024, 1)} KiB)"
sram_c3 = V["ESP32-C3"]["sram_interna"]["valor"]
R["audio_c3_s"] = f"{ap(sram_c3 * 1024 / (16000 * 2), 1)} s"
# Ejercicio: bajar la tensión de 1,1 a 0,9 V (y la frecuencia a la mitad)
r_v = (0.9 / 1.1) ** 2
R["p_tension"] = ap(r_v, 3)
R["p_tension_mitad"] = ap(r_v / 2, 3)
# Ejercicio: sensor H2, 2 s despierto cada hora a 20 mA supuestos
i_h2 = V["ESP32-H2"]["deep_sleep"]["valor"]
d2 = 2 / 3600
act = 20 * d2
dorm = i_h2 / 1000 * (1 - d2)
R["h2_d"] = f"{ap(100 * d2, 3)} %"
R["h2_act"] = f"{ap(act * 1000, 1)} µA"
R["h2_dorm"] = f"{ap(dorm * 1000, 2)} µA"
R["h2_media"] = f"{ap((act + dorm) * 1000, 1)} µA"
R["h2_horas"] = f"≈ {miles(round(1000 / (act + dorm), -2))} h"
R["h2_anios"] = f"{ap(1000 / (act + dorm) / 8766, 1)} años"
R["h2_parte_act"] = f"{ap(100 * act / (act + dorm), 0)} %"
R["max_32"] = miles(2**32 - 1)
R["max_12"] = miles(2**12 - 1)
assert math.isclose(2**12, 4096)
print(json.dumps(R, ensure_ascii=False))
