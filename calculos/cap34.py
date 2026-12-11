"""Capítulo 34 (OLED): memoria, bits en el bus, imágenes por segundo,
refresco del panel, consumo y desgaste.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos de hojas de datos y fuentes:
  - SSD1306 Rev 1.1: GDDRAM de 128 x 64 bits (§8.7); I2C tcycle mín.
    2,5 µs (tabla 13-6); SPI tcycle mín. 100 ns (tabla 13-4);
    ISEG = contraste/256 · IREF · 8, con IREF = 12,5 µA (§8.8);
    FFRM = Fosc/(D·K·Mux), K = 54, Fosc 333/370/407 kHz (§8.3, tabla
    13-1).
  - SH1106 V2.3: SPI tSCYC mín. 250 ns con VDD1 2,4-3,5 V (p. 41).
  - UG-2864HSWEG01 Rev B (panel de 0,96"): ICC 7,3 mA con el 50 % de
    píxeles encendidos a VCC = 9 V; IBAT 17,3 mA con la bomba
    interna; vida mín. 10 000 h a 100 cd/m² hasta el 50 % del brillo.
  - U8g2 2.36.18: búfer _1 = 128 B, _2 = 256 B, _F = 1024 B
    (u8g2_d_memory.c); por página, una transacción de 4 órdenes y los
    128 B en bloques de 24 con su byte de control (u8x8_cad.c).
  - Adafruit SSD1306 2.5.18: malloc(128 · 64/8); bloques de hasta
    127 B de datos más el byte 0x40 (I2C_BUFFER_LENGTH = 128 en el
    núcleo 3.3.13).
  - Fuentes de U8g2: helvR08_tr 1041 B (95 glifos), helvR08_tf 2180 B
    (191 glifos) (u8g2_fonts.c).
Hipótesis (no son medidas):
  - cada transacción I2C añade START y STOP (un periodo cada uno) y
    la dirección (9 bits); cada byte son 9 bits; sin huecos;
  - SPI: 8 bits por byte, sin huecos ni órdenes (se desprecian);
  - solo se cuenta el bus, no lo que tarda la CPU en dibujar.
"""
import json


def num(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


def miles(n):
    return f"{n:,}".replace(",", " ")


r = {}
B = 128 * 64 // 8
r["bytes_imagen"] = f"{miles(B)} B"
r["buf_1"] = "128 B"
r["buf_2"] = "256 B"
r["buf_f"] = f"{miles(B)} B"
r["frac_h2"] = f"≈ {num(100 * B / (320 * 1024), 2)} %"
r["frac_esp32"] = f"≈ {num(100 * B / (520 * 1024), 2)} %"


def bits_trans(n_bytes):
    """Bits de una transacción I2C de escritura con n bytes tras la dirección."""
    return 2 + 9 * (1 + n_bytes)


# U8g2, SSD1306, búfer completo: 8 páginas
pagina = bits_trans(1 + 4)                      # control 0x00 + 4 órdenes
for blq in (24, 24, 24, 24, 24, 8):
    pagina += bits_trans(1 + blq)               # control 0x40 + datos
u8g2 = 8 * pagina
# Adafruit: 9 transacciones de datos (8 de 127 B y una de 8 B)
ada = 8 * bits_trans(1 + 127) + bits_trans(1 + 8)
ideal = 9 * B
r["bits_ideal"] = miles(ideal)
r["bits_u8g2"] = miles(u8g2)
r["bits_ada"] = miles(ada)
r["sobre_u8g2"] = f"≈ {num(100 * (u8g2 / ideal - 1), 0)} %"
r["sobre_ada"] = f"≈ {num(100 * (ada / ideal - 1), 0)} %"
for khz in (100, 400):
    for nombre, bits in (("ideal", ideal), ("u8g2", u8g2), ("ada", ada)):
        t = bits / (khz * 1e3)
        r[f"t_{nombre}_{khz}"] = f"≈ {num(t * 1e3, 1)} ms"
        r[f"fps_{nombre}_{khz}"] = f"≈ {num(1 / t, 1 if khz == 100 else 0)}"
r["i2c_max_khz"] = f"{num(1 / 2.5e-6 / 1e3, 0)} kHz"

for mhz in (1, 4, 8, 10):
    t = B * 8 / (mhz * 1e6)
    r[f"t_spi_{mhz}"] = f"≈ {num(t * 1e3, 2)} ms"
    r[f"fps_spi_{mhz}"] = f"≈ {num(1 / t, 0)}"
r["spi_ssd_mhz"] = f"{num(1 / 100e-9 / 1e6, 0)} MHz"
r["spi_sh_mhz"] = f"{num(1 / 250e-9 / 1e6, 0)} MHz"
r["veces_spi_i2c"] = f"≈ {num((u8g2 / 400e3) / (B * 8 / 8e6), 0)}"

# Refresco del panel (D = 1, Mux = 64)
for nom, fosc in (("min", 333e3), ("tip", 370e3), ("max", 407e3)):
    r[f"ffrm_{nom}"] = f"≈ {num(fosc / (1 * 54 * 64), 0)} Hz"
r["t_fila_us"] = f"≈ {num(54 / 370e3 * 1e6, 0)} µs"
r["t_imagen_panel"] = f"≈ {num(64 * 54 / 370e3 * 1e3, 1)} ms"

# Corriente por segmento y pico de luminancia
for c in (0x7F, 0xCF, 0xFF):
    r[f"iseg_{c:02x}"] = f"≈ {num(c / 256 * 12.5 * 8, 0)} µA"
r["pico_factor"] = "64"

# Consumo del panel de 0,96" y autonomía con una batería de 1000 mAh
r["p_panel_50"] = f"≈ {num(7.3e-3 * 9 * 1e3, 0)} mW"
r["h_1000mah"] = f"≈ {num(1000 / 17.3, 0)} h"
r["h_1000mah_100"] = f"≈ {num(1000 / 23.1, 0)} h"

# Vida
r["vida_24h_dias"] = f"≈ {num(10000 / 24, 0)} días"
r["vida_8h_anos"] = f"≈ {num(10000 / 8 / 365, 1)} años"

# Fuentes
r["font_tr"] = f"{miles(1041)} B"
r["font_tf"] = f"{miles(2180)} B"
r["font_extra"] = f"{miles(2180 - 1041)} B"
r["font_por_glifo"] = f"≈ {num((2180 - 1041) / 96, 0)} B"

# Gráfica: 128 muestras a 50 Hz
r["ventana_s"] = f"{num(128 / 50, 2)} s"
r["mv_por_fila"] = f"≈ {num(3300 / 47, 0)} mV"

# Ejercicios
# e3: posición del píxel (37, 21): página 2, byte 2·128 + 37, bit 5
r["e3_byte"] = f"{2 * 128 + 37}"
# e6: búfer completo de una OLED de 128 x 32 y de 256 x 64 (SSD1322
#     a 4 bits por píxel, como comparación)
r["e6_128x32"] = f"{128 * 32 // 8} B"
r["e6_256x64_4bpp"] = f"{miles(256 * 64 * 4 // 8)} B"
# e7: tiempo del bus por I2C a 400 kHz y a 1 MHz (fuera de hoja)
r["e7_1mhz"] = f"≈ {num(u8g2 / 1e6 * 1e3, 1)} ms"
# e8: solo actualizar 2 páginas (16 filas) en vez de 8
r["e8_t"] = f"≈ {num(2 * pagina / 400e3 * 1e3, 1)} ms"
r["e8_fps"] = f"≈ {num(1 / (2 * pagina / 400e3), 0)}"
# e10: autonomía con 20 % de píxeles: corriente proporcional (hipótesis)
i20 = 17.3 * 20 / 50
r["e10_i"] = f"≈ {num(i20, 1)} mA"
r["e10_h"] = f"≈ {num(1000 / i20, 0)} h"

r["e3_byte_063"] = f"{7 * 128 + 0}"
r["e6_frac_h2"] = f"≈ {num(100 * 256 * 64 * 4 / 8 / (320 * 1024), 1)} %"
r["e7_fps"] = f"≈ {num(1e6 / u8g2, 0)}"
# e2: refresco con 32 filas
r["e2_ffrm"] = f"≈ {num(370e3 / (54 * 32), 0)} Hz"
# e4: ISEG con varios contrastes y media de un píxel con 64 filas
for c in (0x40, 0x80):
    r[f"e4_iseg_{c:02x}"] = f"{num(c / 256 * 12.5 * 8, 0)} µA"
r["e4_media"] = f"≈ {num(0xFF / 256 * 100 / 64, 2)} µA"
# e9: cuatro fuentes _tf frente a 4 MB de flash
r["e9_4f"] = f"{miles(4 * 2180)} B"
r["e9_frac"] = f"≈ {num(100 * 4 * 2180 / (4 * 1024 * 1024), 2)} %"
# e11: ventana a 20 Hz y mV por fila con 32 filas
r["e11_ventana"] = f"{num(128 / 20, 1)} s"
r["e11_mv_fila"] = f"≈ {num(3300 / 31, 0)} mV"
# e12: IMU de 14 bytes a 500 Hz y OLED a 20 imágenes/s, en I2C 400 kHz
t_imu = (9 * (3 + 14) + 3) / 400e3
r["e12_t_imu"] = f"≈ {num(t_imu * 1e3, 2)} ms"
r["e12_imu"] = f"≈ {num(100 * 500 * t_imu, 0)} %"
t_oled = u8g2 / 400e3
r["e12_oled"] = f"≈ {num(100 * 20 * t_oled, 0)} %"
r["e12_total"] = f"≈ {num(100 * (500 * t_imu + 20 * t_oled), 0)} %"
r["e12_perdidas"] = f"≈ {num(t_oled / 2e-3, 0)}"
r["e12_spi"] = f"≈ {num(100 * 20 * B * 8 / 8e6, 0)} %"

print(json.dumps(r, ensure_ascii=False))
