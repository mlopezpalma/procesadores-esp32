"""Capítulo 33 (pantallas sencillas): niveles, tiempos y corrientes.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos de hojas de datos:
  - PCF8574 (TI SCPS068K, §5.3): VIH = 0,7·VCC, VIL = 0,3·VCC;
    fSCL máx. 100 kHz (§5.6).
  - HD44780U (ADE-207-272): VIH1 mín. 2,2 V con VCC 4,5-5,5 V (p. 51);
    instrucciones de 37 µs a 270 kHz (tabla 6); VLCD = VCC − V5 de
    3,0 a 11,0 V (pp. 48 y 51); CGRAM de 64 B.
  - TM1637 (V2.4): reloj «menor de 250 K» (p. 3); anchos de pulso del
    brillo 1/16 ... 14/16 (p. 5).
  - MAX7219 (19-4452 Rev 6): VIH mín. 3,5 V (p. 3); barrido de 8
    dígitos 500/800/1300 Hz; tabla 11 de RSET; intensidad
    (2k + 1)/32 para k = 0..15 (tabla 7); el dígito absorbe 320 mA.
Hipótesis (no son medidas):
  - un nivel alto de I2C vale la tensión de la pull-up (drenador
    abierto); una salida push-pull del ESP32 da como mucho 3,3 V;
  - transacción I2C de un byte = START + 9 + 9 + STOP = 20 periodos;
  - LiquidCrystal_I2C 1.1.4: 3 transacciones por medio byte (dato,
    E = 1, E = 0) y esperas de 1 µs y 50 µs en cada pulso de E;
  - el TM1637 del proyecto 33b: bit = 2 semiperiodos, START = 2,
    STOP = 3, sin contar lo que tarda digitalWrite;
  - todos los LED de la matriz encendidos (el peor caso).
"""
import json


def num(x, dec=1):
    """Número con coma decimal y signo menos tipográfico."""
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def miles(n):
    return f"{n:,}".replace(",", " ")


r = {}

# --- niveles: PCF8574 alimentado a 5 V y a 3,3 V
for vcc in (5.0, 3.3):
    k = "5v" if vcc == 5.0 else "3v3"
    r[f"vih_pcf_{k}"] = f"{num(0.7 * vcc, 2)} V"
    r[f"vil_pcf_{k}"] = f"{num(0.3 * vcc, 2)} V"
    r[f"margen_alto_{k}"] = f"{num(3.3 - 0.7 * vcc, 2)} V"
r["margen_hd44780"] = f"{num(3.3 - 2.2, 1)} V"

# --- contraste: VLCD = VCC − V0 ≥ 3,0 V
for vcc in (5.0, 3.3):
    k = "5v" if vcc == 5.0 else "3v3"
    r[f"v0_max_{k}"] = f"{num(vcc - 3.0, 1)} V"

# --- CGRAM
r["cgram_bytes"] = f"{8 * 8} B"

# --- tiempo de escribir un carácter en el LCD por el PCF8574
PER_TRANS = 20                      # periodos de SCL por transacción
TRANS_CHAR = 6                      # 2 nibbles x 3 escrituras
ESPERAS = 2 * (1 + 50) * 1e-6       # dos pulsos de E
for khz in (100, 400):
    t_bus = TRANS_CHAR * PER_TRANS / (khz * 1e3)
    t = t_bus + ESPERAS
    r[f"lcd_bus_char_{khz}"] = f"{num(t_bus * 1e3, 2)} ms"
    r[f"lcd_char_{khz}"] = f"≈ {num(t * 1e3, 2)} ms"
    r[f"lcd_linea_{khz}"] = f"≈ {num(17 * t * 1e3, 1)} ms"
    r[f"lcd_veces_{khz}"] = f"≈ {num(t / 37e-6, 0)}"
r["lcd_bits_char"] = f"{TRANS_CHAR * PER_TRANS}"
r["lcd_char_s_100"] = f"≈ {num(1 / (TRANS_CHAR * PER_TRANS / 1e5 + ESPERAS), 0)}"

# --- TM1637: tres tramas de 1, 5 y 1 bytes con ACK
bytes_tm = 1 + 5 + 1
semis = bytes_tm * 9 * 2 + 3 * 2 + 3 * 3
r["tm_bits"] = f"{bytes_tm * 9}"
r["tm_semis"] = f"{semis}"
for khz in (100, 250):
    t = semis / (2 * khz * 1e3)
    r[f"tm_t_{khz}"] = f"{num(t * 1e6, 0)} µs"
r["tm_semiperiodo_250"] = f"{num(1 / 250e3 / 2 * 1e6, 0)} µs"
for i, frac in enumerate([1, 2, 4, 10, 11, 12, 13, 14]):
    r[f"tm_brillo_{i}"] = f"{frac}/16 = {num(100 * frac / 16, 2)} %"

# --- MAX7219: barrido, intensidad y corriente
for nom, f in (("min", 500), ("tip", 800), ("max", 1300)):
    r[f"max_digito_us_{nom}"] = f"{num(1 / f / 8 * 1e6, 0)} µs"
r["max_ciclo_ms"] = f"{num(1 / 800 * 1e3, 2)} ms"
for k in (0, 4, 8, 15):
    r[f"max_int_{k}"] = f"{2 * k + 1}/32 ≈ {num(100 * (2 * k + 1) / 32, 1)} %"
ISEG = 40e-3
for k in (4, 15):
    d = (2 * k + 1) / 32
    r[f"max_led_medio_{k}"] = f"{num(ISEG / 8 * d * 1e3, 2)} mA"
    r[f"max_modulo_{k}"] = f"≈ {num(8 * ISEG * d * 1e3, 0)} mA"
    r[f"max_4modulos_{k}"] = f"≈ {num(4 * 8 * ISEG * d * 1e3, 0)} mA"
r["max_led_medio_pico"] = f"{num(ISEG / 8 * 1e3, 0)} mA"
r["max_pico_digito"] = f"{num(8 * ISEG * 1e3, 0)} mA"
r["max_margen_vih"] = f"{num(3.3 - 3.5, 1)} V"
# tabla 11: para 20 mA con LED rojo (2,0 V) y verde/azul (3,0 V)
r["rset_20_2v"] = "28,0 kΩ"
r["rset_20_3v"] = "24,5 kΩ"
# SPI de MD_MAX72XX: 8 MHz, 2 bytes por módulo y fila, 8 filas
for mod in (1, 4):
    t = 8 * (2 * mod * 8) / 8e6
    r[f"max_spi_{mod}"] = f"{num(t * 1e6, 0)} µs"
r["max_spi_10mhz_ns"] = f"{num(1e9 / 10e6, 0)} ns"

# --- ejercicios
# e3: 4 módulos con intensidad 8
d8 = 17 / 32
r["e3_mod"] = f"≈ {num(8 * ISEG * d8 * 1e3, 0)} mA"
r["e3_total"] = f"≈ {num(4 * 8 * ISEG * d8 * 1e3, 0)} mA"
# e5: caracteres por segundo del LCD a 100 kHz y la fracción de 37 µs
r["e5_cps"] = r["lcd_char_s_100"]
# e9: pantalla completa del LCD (32 caracteres + 2 órdenes de cursor)
t_c = TRANS_CHAR * PER_TRANS / 1e5 + ESPERAS
r["e9_pantalla"] = f"≈ {num(34 * t_c * 1e3, 1)} ms"
r["e9_fps"] = f"≈ {num(1 / (34 * t_c), 0)}"
# e10: TM1637 a 100 kHz, 2 actualizaciones por segundo: ocupación
t_tm = semis / 2e5
r["e10_ocupa"] = f"≈ {num(100 * 2 * t_tm, 2)} %"
# e11: corriente media de un LED a intensidad 0 y 15
r["e11_led_0"] = f"{num(ISEG / 8 * 1 / 32 * 1e3, 3)} mA"
r["e11_led_15"] = f"{num(ISEG / 8 * 31 / 32 * 1e3, 2)} mA"

# e12: diseño con 20 mA de pico por segmento, intensidad 15
d15 = 31 / 32
r["e12_mod"] = f"≈ {num(8 * 20e-3 * d15 * 1e3, 0)} mA"
r["e12_8mod"] = f"≈ {num(8 * 8 * 20e-3 * d15 * 1e3, 0)} mA"
r["e12_led"] = f"{num(20e-3 / 8 * d15 * 1e3, 2)} mA"
# e6: bits recibidos 1 0 1 1 0 1 1 0, LSB primero
bits = [1, 0, 1, 1, 0, 1, 1, 0]
r["e6_valor"] = f"0x{sum(b << k for k, b in enumerate(bits)):02X}"

# e4: saltos de brillo del TM1637
r["e4_23"] = f"{num(10 / 4, 1)}"
r["e4_67"] = f"≈ {num(14 / 13, 2)}"
r["e4_67_pct"] = f"≈ {num(100 * (14 / 13 - 1), 0)} %"
# e5: fracción del tiempo que necesita el HD44780
r["e5_frac"] = f"≈ {num(100 * 37e-6 / t_c, 1)} %"
# e8: PCF8574 a 4,5 y 5,5 V con pull-up a 3,3 V
for v in (4.5, 5.5):
    k = str(v).replace(".", "")
    r[f"e8_vih_{k}"] = f"{num(0.7 * v, 2)} V"
    r[f"e8_vil_{k}"] = f"{num(0.3 * v, 2)} V"
    r[f"e8_margen_{k}"] = f"{num(3.3 - 0.7 * v, 2)} V"
# e9: fracción de 100 ms que ocupa reescribir el LCD entero
r["e9_frac"] = f"≈ {num(100 * 34 * t_c / 0.1, 0)} %"
r["e9_celda"] = f"≈ {num(2 * t_c * 1e3, 1)} ms"
# e11: relación de luz media entre las intensidades 15 y 0
r["e11_ratio"] = f"{31 // 1}"

print(json.dumps(r, ensure_ascii=False))
