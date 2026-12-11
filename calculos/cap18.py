"""Capítulo 18 (Ethernet y SDMMC): eficiencia de trama, RMII, W5500
por SPI y caudales de la tarjeta SD.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - IEEE 802.3: preámbulo 7 B + SFD 1 B, cabecera 14 B (destino,
    origen y tipo), carga 46-1500 B, FCS 4 B, separación entre tramas
    12 B (96 bits); 100BASE-TX usa 4B/5B (125 Mbaudios) y MLT-3;
  - RMII: 2 bits por ciclo de un reloj de 50 MHz en cada sentido;
    MII: 4 bits a 25 MHz;
  - cabeceras IPv4 y TCP sin opciones: 20 B + 20 B (RFC 791 y 9293);
  - W5500 (hoja de datos de WIZnet): trama SPI con 2 B de dirección y
    1 B de control antes de los datos; ETH_PHY_SPI_FREQ_MHZ = 20 en
    ETH.h del núcleo 3.3.13;
  - SD (especificación simplificada de la capa física): bloques de
    512 B, CRC16 por línea de datos, bit de inicio y de fin;
    SDMMC_FREQ_DEFAULT 20 MHz y SDMMC_FREQ_HIGHSPEED 40 MHz
    (sd_protocol_types.h de ESP-IDF 5.5).
Hipótesis: factor de velocidad del cable de par trenzado 0,65.
"""
import json


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {}
SOBRE = 7 + 1 + 14 + 4 + 12          # bytes que no son carga
r["sobre_b"] = f"{SOBRE} B"
for carga in (46, 1500):
    r[f"ef_{carga}"] = f"≈ {num(carga / (carga + SOBRE) * 100, 1)} %"
tcp = 1500 - 40
r["mss"] = f"{tcp} B"
r["ef_tcp"] = f"≈ {num(tcp / (1500 + SOBRE) * 100, 1)} %"
r["tcp_mbps"] = f"≈ {num(100 * tcp / (1500 + SOBRE), 1)} Mbit/s"
r["t_trama_1500"] = f"≈ {num((1500 + SOBRE) * 8 / 100e6 * 1e6, 1)} µs"
r["t_trama_min"] = f"≈ {num((46 + SOBRE) * 8 / 100e6 * 1e6, 2)} µs"
r["tramas_s_min"] = f"≈ {num(100e6 / ((46 + SOBRE) * 8), 0)} tramas/s"
r["rmii"] = f"{num(50e6 * 2 / 1e6, 0)} Mbit/s"
r["mii"] = f"{num(25e6 * 4 / 1e6, 0)} Mbit/s"
r["baud_4b5b"] = f"{num(100 * 5 / 4, 0)} Mbaudios"
r["mlt3_f"] = f"{num(125 / 4, 2)} MHz"
v = 0.65 * 3e8
r["prop_100m"] = f"≈ {num(100 / v * 1e9, 0)} ns"
r["bits_100m"] = f"≈ {num(100 / v * 100e6, 0)} bits"

# W5500 por SPI: 3 B de cabecera por ráfaga
for mhz in (20, 40):
    bruto = mhz * 1e6
    util = bruto * 1460 / (1460 + 3)
    r[f"w5500_{mhz}"] = f"≈ {num(util / 1e6, 1)} Mbit/s"
r["w5500_frac_20"] = f"≈ {num(20 * 1460 / 1463 / 100 * 100, 0)} %"

# SD: bloque de 512 B
for nombre, lineas, mhz in (("4b40", 4, 40), ("4b20", 4, 20),
                            ("1b20", 1, 20), ("spi20", 1, 20)):
    bruto = mhz * 1e6 * lineas / 8
    r[f"sd_{nombre}"] = f"{num(bruto / 1e6, 1)} MB/s"
    ciclos = 512 * 8 / lineas + 1 + 16 + 1
    util = 512 / (ciclos / (mhz * 1e6))
    r[f"sd_{nombre}_bloque"] = f"≈ {num(util / 1e6, 2)} MB/s"
r["sd_ciclos_4b"] = f"{512 * 8 // 4 + 18}"
r["sd_ciclos_1b"] = f"{512 * 8 + 18}"
# ejercicio: 1 MB en 4 bits a 40 MHz sin coste de la tarjeta
r["e_1mb_ms"] = f"≈ {num(1024 * 1024 / 20e6 * 1e3, 1)} ms"
# ejercicio: registro de 64 B cada 10 ms -> caudal
r["e_log_bs"] = f"{num(64 / 0.010, 0)} B/s"
r["sd_marco_pct"] = f"≈ {num((1042 - 1024) / 1042 * 100, 1)} %"
# ejercicio 1: 100 B de carga
r["ef_100"] = f"≈ {num(100 / (100 + SOBRE) * 100, 1)} %"
# ejercicio 7: 1 MB a 20 MB/s y medido a 2 MB/s
t_bus = 1024 * 1024 / 20e6
t_med = 1024 * 1024 / 2e6
r["e7_bus_ms"] = f"≈ {num(t_bus * 1e3, 1)} ms"
r["e7_med_ms"] = f"≈ {num(t_med * 1e3, 0)} ms"
r["e7_activo"] = f"≈ {num(t_bus / t_med * 100, 0)} %"
r["e7_ocupada"] = f"≈ {num((1 - t_bus / t_med) * 100, 0)} %"
# ejercicio 9: líneas que hay que guardar durante 250 ms
r["e9_lineas"] = f"{int(0.250 / 0.010)}"
r["e9_ram"] = f"{int(0.250 / 0.010) * 64} B"
r["e9_spi_pct"] = f"≈ {num(6400 / 2.5e6 * 100, 2)} %"
r["e9_w5500_pct"] = f"≈ {num(6400 * 8 / 20e6 * 100, 2)} %"
# ejercicio 12: tramas mínimas por segundo y 20 µs por trama
n = 100e6 / ((46 + SOBRE) * 8)
r["e12_carga"] = f"≈ {num(n * 20e-6 * 100, 0)} %"
print(json.dumps(r, ensure_ascii=False))
