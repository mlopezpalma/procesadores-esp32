"""Capítulo 15 (CAN/TWAI): temporización del bit, longitud del bus,
longitud de las tramas, carga del bus y contadores de error.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Fuentes de los datos (no son cálculos):
  - relojes del TWAI: APB de 80 MHz en ESP32, S2, S3 y C3 y cristal de
    40 MHz en C6 y de 32 MHz en H2 (TWAI_CLK_SRC_DEFAULT en
    clk_tree_defs.h y CONFIG_XTAL_FREQ = 32 en el sdkconfig.h del H2,
    ESP-IDF 5.5.6); el divisor (BRP) debe ser par
    (twai_ll_check_brp_validation en twai_ll.h); TSEG1 de 1 a 16 TQ,
    TSEG2 de 1 a 8 TQ y SJW de 1 a 4 TQ (registros del SJA1000, que
    el TWAI imita; compruébalo en el manual técnico de tu variante);
  - SN65HVD230 (TI, SLOS346O): retardo de bucle típico de 70 ns con
    Rs a masa; regla de 5 ns/m de propagación en par trenzado;
  - CAN 2.0 (Bosch, 1991): error pasivo con TEC o REC ≥ 128, bus-off
    con TEC ≥ 256, recuperación tras 128 × 11 bits recesivos.
Hipótesis (no son medidas):
  - por nodo, 70 ns del transceptor más 80 ns del controlador y de la
    matriz GPIO (supuesto) = 150 ns, en cada sentido;
  - del tiempo hasta el punto de muestreo se reservan el segmento de
    sincronización (1 TQ) y SJW para la resincronización; el resto
    es el que puede gastar la señal en ir al nodo más lejano y volver.
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from decodificadores.can import (TramaCAN, bits_trama,  # noqa: E402
                                 longitud_trama)

RELOJES = {"apb": 80e6, "xtal": 40e6, "xtal32": 32e6}
RATES = [125e3, 250e3, 500e3, 1e6]
T_NODO = 150e-9
T_CABLE = 5e-9            # s/m
PM = 0.875


def num(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def miles(x, dec=0):
    return f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")


def kb(rate):
    return f"{rate / 1e3:g}".replace(".", ",")


def temporizacion(clk, rate, pm=PM):
    """La configuración con más TQ por bit (8-25) que da exactamente
    el punto de muestreo pm con un BRP par. None si no hay."""
    for n in range(25, 7, -1):
        brp = clk / (rate * n)
        if abs(brp - round(brp)) > 1e-9:
            continue
        brp = round(brp)
        tseg1 = pm * n - 1
        if brp % 2 or brp < 2 or abs(tseg1 - round(tseg1)) > 1e-9:
            continue
        tseg1 = round(tseg1)
        tseg2 = n - 1 - tseg1
        if not (1 <= tseg1 <= 16 and 1 <= tseg2 <= 8):
            continue
        sjw = min(4, tseg2)
        return {"brp": brp, "n": n, "tseg1": tseg1, "tseg2": tseg2,
                "sjw": sjw, "tq": brp / clk}
    return None


def l_max(rate, cfg):
    """Longitud máxima del bus con las hipótesis del encabezado."""
    tb = 1 / rate
    tq = tb / cfg["n"]
    disponible = (1 + cfg["tseg1"]) * tq - tq - cfg["sjw"] * tq
    return (disponible - 2 * T_NODO) / (2 * T_CABLE)


def tolerancia(cfg):
    """Tolerancia de reloj admisible (Hartwich y Bassemir, «The
    Configuration of the CAN Bit Timing», Bosch, 1999), con
    PS1 = PS2 = TSEG2 como cota prudente."""
    n, sjw, ps2 = cfg["n"], cfg["sjw"], cfg["tseg2"]
    c1 = sjw / (20 * n)
    c2 = ps2 / (2 * (13 * n - ps2))
    return min(c1, c2)


r = {}
for nombre, clk in RELOJES.items():
    for rate in RATES:
        k = f"{nombre}_{kb(rate)}"
        c = temporizacion(clk, rate)
        if c is None:
            r[f"cfg_{k}"] = "no hay"
            continue
        tq_ns = f"{c['tq'] * 1e9:g}".replace(".", ",")
        r[f"cfg_{k}"] = (f"BRP {c['brp']}, {c['n']} TQ de "
                         f"{tq_ns} ns, TSEG1 {c['tseg1']},"
                         f" TSEG2 {c['tseg2']}, SJW {c['sjw']}")
        r[f"tol_{k}"] = f"≈ {num(100 * tolerancia(c), 2)} %"
        if nombre == "apb":
            r[f"lmax_{kb(rate)}"] = f"≈ {num(l_max(rate, c), 0)} m"
            r[f"tbit_{kb(rate)}"] = f"{num(1e6 / rate, 0)} µs"
            r[f"tsp_{kb(rate)}"] = f"{PM * 1e6 / rate:g} µs".replace(".", ",")
# la configuración del libro a 500 kbit/s
apb = temporizacion(80e6, 500e3)
xt = temporizacion(40e6, 500e3)
r["tq_apb"] = f"{num(apb['tq'] * 1e9, 0)} ns"
r["tq_xtal"] = f"{num(xt['tq'] * 1e9, 0)} ns"
r["q_apb"] = f"{num(80e6 / apb['brp'] / 1e6, 0)} MHz"
r["q_xtal"] = f"{num(40e6 / xt['brp'] / 1e6, 0)} MHz"
r["brp_xtal_16"] = num(40e6 / (500e3 * 16), 0)
r["brp_xtal32_16"] = num(32e6 / (500e3 * 16), 0)
r["brp_xtal32_8"] = num(32e6 / 4e6, 0)
r["sp_idf_500"] = f"{num(100 * (1 + 11) / 16, 0)} %"
r["sp_idf_500_xtal"] = f"{num(100 * (1 + 15) / 20, 0)} %"
r["t_nodo"] = f"{num(T_NODO * 1e9, 0)} ns"

# --- tramas
for n in (0, 1, 2, 4, 8):
    r[f"bits_std_{n}"] = f"{longitud_trama(n, peor=False)}"
    r[f"bits_std_peor_{n}"] = f"{longitud_trama(n)}"
    r[f"bits_ext_{n}"] = f"{longitud_trama(n, True, peor=False)}"
    r[f"bits_ext_peor_{n}"] = f"{longitud_trama(n, True)}"
r["t_std8_500"] = f"{num(longitud_trama(8) / 500e3 * 1e6, 0)} µs"
r["t_std8_500_min"] = f"{num(longitud_trama(8, peor=False) / 500e3 * 1e6, 0)} µs"
r["ef_std8"] = f"≈ {num(100 * 64 / longitud_trama(8), 0)} %"
r["ef_std8_min"] = f"≈ {num(100 * 64 / longitud_trama(8, peor=False), 0)} %"
r["tramas_s_500"] = f"≈ {miles(500e3 / longitud_trama(8))}"
r["caudal_500"] = f"≈ {num(500e3 / longitud_trama(8) * 8 / 1e3, 1)} kB/s"
ej = TramaCAN(0x0A5, b"\xCA\xFE")
r["bits_ej"] = f"{len(bits_trama(ej)) + 3}"
r["rell_ej"] = f"{len(bits_trama(ej)) + 3 - longitud_trama(2, peor=False)}"

# carga de un bus de ejemplo: 3 nodos, 8 bytes cada 10 ms, 500 kbit/s
carga = 3 * longitud_trama(8) * 100 / 500e3
r["carga_3n"] = f"≈ {num(100 * carga, 1)} %"
# 15c cuenta sin relleno
r["carga_3n_min"] = f"≈ {num(100 * 3 * longitud_trama(8, peor=False) * 100 / 500e3, 1)} %"

# --- errores
r["recuperacion_bits"] = f"{128 * 11}"
r["recuperacion_500"] = f"≈ {num(128 * 11 / 500e3 * 1e3, 1)} ms"
r["intentos_pasivo"] = f"{128 // 8}"
r["intentos_busoff"] = f"{256 // 8}"

# --- ejercicios
r["e3_bits"] = f"{longitud_trama(4, peor=False)}"
r["e3_peor"] = f"{longitud_trama(4)}"
r["e3_us"] = (f"{num(longitud_trama(4, peor=False) / 250e3 * 1e6, 0)}"
              f"–{num(longitud_trama(4) / 250e3 * 1e6, 0)} µs")
c250 = temporizacion(80e6, 250e3)
r["e7_l"] = f"≈ {num(l_max(250e3, c250), 0)} m"
T_NODO_LENTO = 535e-9 + 80e-9          # Rs con 100 kΩ (hoja de TI) + 80 ns del controlador
dif = 2 * (T_NODO_LENTO - T_NODO) / (2 * T_CABLE)
r["e7_lento"] = f"≈ {num(l_max(250e3, c250) - dif, 0)} m"
r["e7_dif"] = f"≈ {num(dif, 0)} m"
carga_e8 = (10 * longitud_trama(8) * 50 + 20 * longitud_trama(2) * 100) \
    / 250e3
r["e8_carga"] = f"≈ {num(100 * carga_e8, 1)} %"
r["e8_carga_500"] = f"≈ {num(100 * carga_e8 / 2, 1)} %"
r["e9_brp"] = num(80e6 / (1e6 * 10), 0)
r["e9_sp"] = f"{num(100 * (1 + 7) / 10, 0)} %"
r = {k: re.sub(r"(?<![\w])-(?=\d)", "−", v) for k, v in r.items()}
print(json.dumps(r, ensure_ascii=False))
