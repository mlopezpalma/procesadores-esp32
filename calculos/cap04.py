"""Capítulo 4 — números calculados: antirrebote RC, ciclos de reloj y temporizadores.

Imprime un único JSON {clave: texto ya formateado} (coma decimal, unidad y ≈ cuando se redondea).
Hipótesis y fuentes de cada número en los comentarios.
"""
import json
import math


def es(x, dec=1):
    """Número con coma decimal."""
    return f"{x:.{dec}f}".replace(".", ",")


r = {}

# --- Antirrebote RC -------------------------------------------------------
# Circuito: R1 (pull-up a 3,3 V) -> nodo A; pulsador de A a GND; R2 de A al pin; C del pin a GND.
# Pulsar: C se descarga por R2 (tau = R2·C). Soltar: C se carga por R1 + R2 (tau = (R1+R2)·C).
# Umbrales (hoja de datos del ESP32 v5.3, características DC): V_IH >= 0,75·VDD y V_IL <= 0,25·VDD.
VDD = 3.3
R1, R2, C = 10e3, 10e3, 1e-6
f_ih, f_il = 0.75, 0.25
tau_pulsar = R2 * C
tau_soltar = (R1 + R2) * C
t_pulsar = tau_pulsar * math.log(1 / f_il)          # de VDD a 0,25·VDD
t_soltar = tau_soltar * math.log(1 / (1 - f_ih))    # de 0 a 0,75·VDD
r["r1"] = "10 kΩ"
r["r2"] = "10 kΩ"
r["c"] = "1 µF"
r["tau_pulsar"] = f"{es(tau_pulsar * 1e3, 0)} ms"
r["tau_soltar"] = f"{es(tau_soltar * 1e3, 0)} ms"
r["ln4"] = f"≈ {es(math.log(4), 3)}"
r["t_pulsar"] = f"≈ {es(t_pulsar * 1e3, 1)} ms"
r["t_soltar"] = f"≈ {es(t_soltar * 1e3, 1)} ms"
r["vih"] = f"{es(f_ih * VDD, 3)} V"
r["vil"] = f"{es(f_il * VDD, 3)} V"
# Corriente de pico al pulsar si no hubiera R2: C cargado a VDD contra un contacto de ~0,1 Ω (hipótesis).
r["i_pico_sin_r2"] = f"≈ {es(VDD / 0.1, 0)} A"
r["i_pico_con_r2"] = f"≈ {es(VDD / R2 * 1e3, 2)} mA"
# Comprobación de un rebote de 1 ms (hipótesis: los rebotes típicos duran < 5 ms):
# durante un contacto de 1 ms el condensador solo baja a VDD·exp(-1/10).
v_tras_1ms = VDD * math.exp(-1e-3 / tau_pulsar)
r["v_tras_rebote_1ms"] = f"≈ {es(v_tras_1ms, 2)} V"
# Constante para el ejercicio de diseño: C para que soltar tarde 20 ms con R1 = R2 = 10 kΩ.
c_20 = 20e-3 / ((R1 + R2) * math.log(4))
r["c_para_20ms"] = f"≈ {es(c_20 * 1e6, 2)} µF"
# Con el valor comercial de 0,68 µF (serie E6):
c_e6 = 0.68e-6
r["t_soltar_068"] = f"≈ {es((R1 + R2) * c_e6 * math.log(4) * 1e3, 1)} ms"
r["t_pulsar_068"] = f"≈ {es(R2 * c_e6 * math.log(4) * 1e3, 1)} ms"
r["v_rebote_068"] = f"≈ {es(VDD * math.exp(-1e-3 / (R2 * c_e6)), 2)} V"

# --- Ciclos de reloj ------------------------------------------------------
# Frecuencias máximas de variantes.json (240, 160 y 96 MHz).
for f in (240, 160, 96):
    r[f"ciclo_{f}"] = f"≈ {es(1e3 / f, 2)} ns"
# Latencia de ejemplo para el texto: 600 ciclos (hipótesis de orden de magnitud, no medida).
r["ej_600_ciclos_240"] = f"{es(600 / 240, 1)} µs"
r["ej_600_ciclos_160"] = f"{es(600 / 160, 2)} µs"
# Desbordamiento del contador de ciclos de 32 bits a 240 MHz.
r["desborde_ciclos_240"] = f"≈ {es(2**32 / 240e6, 1)} s"

# --- Temporizadores -------------------------------------------------------
# timerBegin(1 MHz): 1 tick = 1 µs. Alarma para 1 kHz: 1000 ticks.
r["tick_1mhz"] = "1 µs"
r["alarma_1khz"] = "1000"
# Contador de 54 bits (S3, C3, C6, H2 según soc_caps.h) y 64 bits (ESP32, S2) a 1 MHz.
anio = 365.25 * 24 * 3600
r["desborde_54_1mhz"] = f"≈ {es(2**54 / 1e6 / anio, 0)} años"
r["desborde_64_1mhz"] = f"≈ {2**64 / 1e6 / anio / 1e3:.0f}".replace(",", ".") + " mil años"
# esp_timer cuenta en µs con int64: más de cien mil años antes de desbordar.
r["desborde_esp_timer"] = f"≈ {2**63 / 1e6 / anio / 1e3:.0f} mil años"
# Fluctuación de 1 tick del planificador (CONFIG_FREERTOS_HZ = 1000): 1 ms.
r["tick_freertos"] = "1 ms"

print(json.dumps(r, ensure_ascii=False))
