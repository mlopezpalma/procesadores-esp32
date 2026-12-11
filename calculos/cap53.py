"""Capítulo 53 (Ethernet en la práctica): PoE, caudal del W5500 por
SPI frente a RMII, varios W5500 en un bus y tiempos de conmutación.

Imprime un único JSON {clave: texto ya formateado} para el maquetador.
Datos y fuentes:
  - PoE tipo 1 (802.3af) y tipo 2 (802.3at), tabla de normas de la hoja
    de datos TPS2379 de Texas Instruments: PSE 15,4 W a 44 V como
    mínimo, PD 12,95 W, resistencia del bucle 20 Ω; tipo 2: 30 W a
    50 V, PD 25,5 W, 12,5 Ω. Clases: 1 hasta 3,84 W, 2 hasta 6,49 W,
    3 hasta 12,95 W en el PD.
  - Trama Ethernet: 14 B de cabecera + 4 B de FCS; IPv4 y TCP sin
    opciones, 20 + 20 B (RFC 791 y RFC 9293); MSS de 1460 B.
  - W5500 (hoja de datos de WIZnet): 3 B de cabecera SPI por acceso;
    en modo MACRAW cada trama recibida lleva delante 2 B de longitud.
    ETH_PHY_SPI_FREQ_MHZ = 20 en ETH.h del núcleo 3.3.13.
Hipótesis (se dicen en el texto): 4 accesos SPI extra de 5 B por trama
para leer y actualizar los punteros del búfer; un ACK TCP de 64 B por
cada 2 segmentos; rendimiento del convertidor CC/CC del PD 85 %.
"""
import json


def num(x, dec=1):
    s = f"{x:,.{dec}f}"
    return s.replace(",", " ").replace(".", ",").replace(" ", ".")


r = {}

# ---------------------------------------------------------------- PoE
P_PSE, V_MIN, R_BUCLE, P_PD = 15.4, 44.0, 20.0, 12.95
i_max = P_PSE / V_MIN
perdida = i_max ** 2 * R_BUCLE
r["poe_i"] = f"≈ {num(i_max * 1000, 0)} mA"
r["poe_perdida"] = f"≈ {num(perdida, 2)} W"
r["poe_pd"] = f"≈ {num(P_PSE - perdida, 2)} W"
r["poe_caida"] = f"≈ {num(i_max * R_BUCLE, 1)} V"
r["poe_v_pd"] = f"≈ {num(V_MIN - i_max * R_BUCLE, 1)} V"
ETA = 0.85
util = P_PD * ETA
r["poe_util"] = f"≈ {num(util, 1)} W"
r["poe_i5v"] = f"≈ {num(util / 5, 1)} A"
r["poe_i33"] = f"≈ {num(util / 3.3, 1)} A"
# tipo 2
i2 = 30 / 50
r["poe2_i"] = f"{num(i2 * 1000, 0)} mA"
r["poe2_perdida"] = f"{num(i2 ** 2 * 12.5, 1)} W"
r["poe2_pd"] = f"{num(30 - i2 ** 2 * 12.5, 1)} W"
# Placa de ejemplo: 1 W de consumo (hipótesis) -> clase 1 basta
CONSUMO = 1.0
r["placa_w"] = f"{num(CONSUMO, 1)} W"
r["placa_entrada"] = f"≈ {num(CONSUMO / ETA, 2)} W"
r["placa_margen"] = f"≈ {num(3.84 / (CONSUMO / ETA), 1)} veces"

# --------------------------------------------- caudal del W5500 por SPI
MSS, CABECERAS = 1460, 14 + 20 + 20          # trama sin FCS en MACRAW
trama = MSS + CABECERAS
spi_trama = trama + 2 + 3 + 4 * 5             # longitud, cabecera, punteros
ack = (64 + 2 + 3 + 4 * 5) / 2                # medio ACK por segmento
r["w_trama"] = f"{trama} B"
r["w_spi_trama"] = f"{spi_trama} B"
r["w_ack"] = f"≈ {num(ack, 0)} B"
for mhz in (20, 40):
    bits_s = mhz * 1e6
    seg_s = bits_s / ((spi_trama + ack) * 8)
    mbps = seg_s * MSS * 8 / 1e6
    r[f"w_{mhz}"] = f"≈ {num(mbps, 1)} Mbit/s"
    r[f"w_{mhz}_seg"] = f"≈ {num(seg_s, 0)} segmentos/s"
r["w_ef"] = f"≈ {num(MSS / (spi_trama + ack) * 100, 1)} %"
r["rmii_tcp"] = f"≈ {num(100 * MSS / (MSS + CABECERAS + 4 + 8 + 12), 1)} Mbit/s"
# Varios W5500 en el mismo bus a 20 MHz: se reparten el bus
w20 = 20e6 / ((spi_trama + ack) * 8) * MSS * 8 / 1e6
for n in (2, 3):
    r[f"w_reparto_{n}"] = f"≈ {num(w20 / n, 1)} Mbit/s"

# ----------------------- MQTT por cable: una medida de 60 B cada segundo
carga = 60 + 2 + 20                            # carga, cabecera MQTT y tema
r["mqtt_bps"] = f"≈ {num((carga + 54 + 4) * 8, 0)} bit/s"
r["mqtt_frac"] = f"≈ {num((carga + 54 + 4) * 8 / (w20 * 1e6) * 100, 4)} %"

# --------------------------------------------- conmutación cable -> WiFi
# Hipótesis del texto: detección de enlace caído (instantánea en el PHY,
# hasta 1 s de sondeo), keepalive de MQTT de 15 s y reconexión en 2 s
r["conm_peor"] = f"≈ {num(1 + 15 + 2, 0)} s"
r["conm_mejor"] = f"≈ {num(0 + 2, 0)} s"

# ------------------------------------------------------- ejercicios
# 6: 50 m de cable (10 Ω de bucle) con la misma corriente
r["e6_perdida"] = f"≈ {num(i_max ** 2 * 10, 2)} W"
r["e6_v"] = f"≈ {num(V_MIN - i_max * 10, 1)} V"
r["e6_pd"] = f"≈ {num(P_PSE - i_max ** 2 * 10, 2)} W"
# 7: placa de 2,5 W con un convertidor del 85 %
e7 = 2.5 / ETA
r["e7_entrada"] = f"≈ {num(e7, 2)} W"
r["e7_placas"] = f"{int(60 // 4.0)}"
# 9: W5500 a 30 MHz
r["e9_30"] = f"≈ {num(30e6 / ((spi_trama + ack) * 8) * MSS * 8 / 1e6, 1)} Mbit/s"
# 10: medidas y OTA
r["e10_bps"] = f"{num(200 * 8 / 0.1, 0)} bit/s"
r["e10_frac"] = f"≈ {num(200 * 8 / 0.1 / (w20 * 1e6) * 100, 2)} %"
r["e10_ota_w"] = f"≈ {num(1.2e6 * 8 / (w20 * 1e6), 2)} s"
r["e10_ota_r"] = f"≈ {num(1.2e6 * 8 / (100 * MSS / (MSS + 54 + 4 + 8 + 12) * 1e6), 2)} s"

print(json.dumps(r, ensure_ascii=False))
