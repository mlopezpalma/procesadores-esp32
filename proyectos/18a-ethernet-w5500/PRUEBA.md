# PRUEBA — 18a-ethernet-w5500

## Material
- Una placa de las seis variantes.
- Un módulo W5500 (por ejemplo, WIZ850io o un módulo W5500 «mini») de 3,3 V.
- Un cable de red a un enrutador con DHCP y salida a Internet.

## Conexiones
| Pin del W5500 | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| SCLK | 18 | 36 | 12 | 6 | 6 | 4 |
| MISO | 19 | 37 | 13 | 5 | 2 | 0 |
| MOSI | 23 | 35 | 11 | 7 | 7 | 5 |
| SCS (CS) | 4 | 34 | 10 | 10 | 18 | 1 |
| INT | 21 | 33 | 14 | 3 | 3 | 2 |
| RST | 22 | 38 | 9 | 4 | 22 | 3 |
| 3V3 y GND | 3V3, GND | 3V3, GND | 3V3, GND | 3V3, GND | 3V3, GND | 3V3, GND |

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Conecta el cable de red. Espera la IP.
3. Desconecta el cable 5 s y vuelve a conectarlo.

## Debe verse
- `Enlace arriba (cable y autonegociación)`, luego `IP 192.168.…  máscara 255.255.255.0  puerta …` y `MAC …  100 Mbit/s  completo dúplex`.
- Cada 30 s: `HTTP: conexión … ms, … bytes en … ms` (valores pendientes de medir en placa).
- Al quitar el cable: `Enlace caído: ¿cable?`; al ponerlo, de nuevo la IP.
