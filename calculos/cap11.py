"""Capítulo 11 — I2C: resistencia de pull-up, capacidad y caudal.

Imprime un único JSON {clave: texto ya formateado} que el capítulo
cita con {=cap11.clave}.

Hipótesis:
- VDD = 3,3 V; VOL máx. = 0,4 V con IOL = 3 mA (NXP UM10204, modos
  estándar y rápido).
- Tiempo de subida máximo tr (del 30 % al 70 % de VDD): 1000 ns
  (estándar, 100 kHz), 300 ns (rápido, 400 kHz) y 120 ns (rápido+,
  1 MHz) (NXP UM10204).
- Subida RC: v(t) = VDD·(1 − e^(−t/RC)); del 30 % al 70 % tarda
  RC·ln(0,7/0,3) = 0,8473·RC.
- Caudal: cada byte son 9 bits (8 + ACK); START, START repetido y
  STOP cuentan un periodo de reloj cada uno; sin huecos entre bytes
  (el controlador real añade alguno: el caudal real es menor).
"""
import json
import math

VDD, VOL, IOL = 3.3, 0.4, 3e-3
TR = {"std": 1000e-9, "fast": 300e-9, "fplus": 120e-9}
FREC = {"std": 100e3, "fast": 400e3, "fplus": 1e6}
K = math.log(0.7 / 0.3)
E12 = [1.0, 1.2, 1.5, 1.8, 2.2, 2.7, 3.3, 3.9, 4.7, 5.6, 6.8, 8.2]


def coma(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",")


def ohm(r, dec=1):
    if r >= 1e3:
        return f"{coma(r / 1e3, dec)} kΩ"
    return f"{r:.0f} Ω"


def e12_bajo(r):
    """Mayor valor E12 que no supera r."""
    mejor = None
    for dec in (1e2, 1e3, 1e4):
        for v in E12:
            if v * dec <= r:
                mejor = v * dec
    return mejor


def bits_escritura(n):
    return 9 * (1 + n) + 2           # START + dirección + n datos + STOP


def bits_lectura_registro(n):
    # START, dir+E, registro, Sr, dir+L, n datos, STOP
    return 9 * (3 + n) + 3


out = {}
rmin = (VDD - VOL) / IOL
out["rmin"] = f"≈ {ohm(rmin)}" if rmin < 1e3 else f"≈ {ohm(rmin, 2)}"
out["k"] = coma(K, 4)
out["vil"] = f"{coma(0.3 * VDD, 2)} V"
out["vih"] = f"{coma(0.7 * VDD, 2)} V"
for modo, tr in TR.items():
    for cb in (50, 100, 200, 400):
        rmax = tr / (K * cb * 1e-12)
        out[f"rmax_{modo}_{cb}"] = f"≈ {ohm(rmax)}"
        rec = e12_bajo(0.8 * rmax)
        if rec is None or rec < rmin:
            out[f"rec_{modo}_{cb}"] = "imposible con 3 mA"
        else:
            out[f"rec_{modo}_{cb}"] = ohm(rec)

# la pull-up típica de un módulo: 4,7 kΩ y 10 kΩ con 100 pF
for r in (4.7e3, 10e3):
    tr = K * r * 100e-12
    out[f"tr_{int(r)}_100"] = f"≈ {tr * 1e9:.0f} ns"
# corriente al bajar la línea con 4,7 kΩ
out["i_4k7"] = f"≈ {coma((VDD - VOL) / 4.7e3 * 1e3, 2)} mA"
out["i_1k"] = f"≈ {coma((VDD - VOL) / 1e3 * 1e3, 1)} mA"
# constante de tiempo de 4,7 kΩ con 100 pF
out["tau_4k7_100"] = f"{4.7e3 * 100e-12 * 1e9:.0f} ns"

# capacidad: 10 pF por dispositivo (Ci máx. de UM10204) + cableado
CI, CABLE = 10, 100
out["n_dispositivos"] = str((400 - CABLE) // CI)

# caudal
for nombre, f in (("100", 100e3), ("400", 400e3)):
    out[f"tbit_{nombre}"] = f"{1e6 / f:g}".replace(".", ",") + " µs"
    out[f"tbyte_{nombre}"] = f"{coma(9e6 / f, 1)} µs"
    out[f"bruto_{nombre}"] = f"≈ {coma(f / 9 / 1e3, 1)} kB/s"
    for n in (1, 6, 14, 32):
        b = bits_lectura_registro(n)
        t = b / f
        out[f"bits_lect_{n}"] = str(b)
        out[f"t_lect_{n}_{nombre}"] = (
            f"≈ {coma(t * 1e6, 0)} µs" if t < 1e-3
            else f"≈ {coma(t * 1e3, 2)} ms")
        out[f"caudal_{n}_{nombre}"] = f"≈ {coma(n / t / 1e3, 1)} kB/s"
        out[f"ef_{n}"] = f"≈ {100 * 8 * n / b:.0f} %"
        out[f"ocupa_1k_{n}_{nombre}"] = f"≈ {100 * t * 1e3:.0f} %"
    out[f"t_escr_1_{nombre}"] = f"≈ {coma(bits_escritura(1) / f * 1e6, 0)} µs"
out["bits_escr_1"] = str(bits_escritura(1))

# recuperación del bus: 9 pulsos a 100 kHz
out["t_rec"] = f"{9 * 10} µs"

# ---------------------------------------------- datos de los ejercicios
# E3: escribir un registro (dirección, registro, valor) a 100/400 kHz
b = bits_escritura(2)
out["e3_bits"] = str(b)
out["e3_t100"] = f"{b / 100e3 * 1e6:.0f} µs"
out["e3_t400"] = f"≈ {coma(b / 400e3 * 1e6, 1)} µs"
# E5: rápido con 150 pF
rmax = TR["fast"] / (K * 150e-12)
out["e5_rmax"] = f"≈ {ohm(rmax, 2)}"
out["e5_rec"] = ohm(e12_bajo(0.8 * rmax))
# E6: módulos con 4,7 kΩ en paralelo
for m in (3, 5):
    r = 4.7e3 / m
    out[f"e6_r{m}"] = f"≈ {ohm(r, 2)}" if r >= 1e3 else f"≈ {ohm(r)}"
    out[f"e6_i{m}"] = f"≈ {coma((VDD - VOL) / r * 1e3, 2)} mA"
    out[f"e6_tr{m}_100"] = f"≈ {K * r * 100e-12 * 1e9:.0f} ns"
# E7: IMU de 14 bytes a 500 Hz y 1 kHz
for nombre, f in (("100", 100e3), ("400", 400e3)):
    t = bits_lectura_registro(14) / f
    out[f"e7_500_{nombre}"] = f"≈ {100 * t * 500:.0f} %"
# E9: barrido del escáner: 112 direcciones de 11 bits
b = 112 * bits_escritura(0)
out["e9_bits"] = str(b)
out["e9_t100"] = f"≈ {coma(b / 100e3 * 1e3, 1)} ms"
out["e9_t400"] = f"≈ {coma(b / 400e3 * 1e3, 1)} ms"
# E10: 2 m de cable a 60 pF/m, 6 módulos de 10 pF y el ESP32 (10 pF)
cb = 2 * 60 + 6 * 10 + 10
out["e10_cb"] = f"{cb} pF"
for modo in ("std", "fast"):
    rmax = TR[modo] / (K * cb * 1e-12)
    out[f"e10_rmax_{modo}"] = f"≈ {ohm(rmax, 2)}"
    out[f"e10_rec_{modo}"] = ohm(e12_bajo(0.8 * rmax))
# E14: medio periodo alto de SCL a 400 kHz (subida que borra pulsos)
out["e14_alto"] = f"{coma(0.5 / 400e3 * 1e6, 2)} µs"

print(json.dumps(out, ensure_ascii=False))
