# Prueba en placa — 48b-pasarela-wifi-zigbee

## Material
- Un ESP32-S3 DevKitC-1 (o un ESP32) y un ESP32-H2 (o C6) con el firmware `ot_rcp` de ESP-IDF v5.5.
- Cuatro cables y la red WiFi de casa.

## Conexiones
| Señal | S3 | H2 |
|---|---|---|
| RX de la pasarela ← TX del RCP | GPIO4 | GPIO24 (U0TXD) |
| TX de la pasarela → RX del RCP | GPIO5 | GPIO23 (U0RXD) |
| Alimentación del H2 | 3V3 | 3V3 (sin USB conectado en el H2) |
| GND | GND | GND |

## Pasos
1. Graba `ot_rcp` en el H2 con ESP-IDF (`idf.py set-target esp32h2`, `idf.py -p <puerto> build flash`).
2. Crea `include/secretos.h` con tu WiFi y sube la pasarela al S3.
3. En menos de 180 s, une un nodo del capítulo 47.

## Debe verse
- `Red Zigbee en el canal …, PAN 0x…`.
- `Hora NTP en el cluster Time: …` cuando hay WiFi.
- Cada 30 s, el estado de la WiFi y la lista de vecinos con su LQI.
- Si el RCP no responde: `Zigbee no arranca: ¿el RCP tiene ot_rcp y los cables TX/RX cruzados?`.
