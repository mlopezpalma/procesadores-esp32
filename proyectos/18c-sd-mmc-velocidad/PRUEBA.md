# PRUEBA — 18c-sd-mmc-velocidad

## Material
- Una placa ESP32 o ESP32-S3.
- Un adaptador de microSD **sin** regulador ni traductor de niveles (los de 5 V para Arduino solo sirven para SPI) y una tarjeta microSD formateada en FAT32.
- Cinco resistencias de 10 kΩ de *pull-up* a 3,3 V para CMD y D0-D3 (CLK no la lleva: la guía *SD Pull-up Requirements* de ESP-IDF no la pide).

## Conexiones
| Señal de la tarjeta | Modo SPI | ESP32 | S3 |
|---|---|---|---|
| CLK | SCK | 14 | 12 |
| CMD | MOSI | 15 | 11 |
| D0 | MISO | 2 | 13 |
| D1 | — | 4 | 14 |
| D2 | — | 12 | 9 |
| D3 | CS | 13 | 10 |
| VDD y VSS | | 3V3, GND | 3V3, GND |

ESP32: el GPIO12 (D2) es pin de arranque. Si la placa no arranca con la tarjeta puesta, quita la *pull-up* de D2 al grabar o prueba solo el modo de 1 bit (sin D1 ni D2). No quemes eFuses sin leer el capítulo 18: es irreversible.

## Pasos
1. `pio run -e esp32s3 -t upload` y `pio device monitor`.
2. Quita la alimentación, espera 2 s y vuelve a darla. Anota las cuatro líneas de velocidad.
3. Pulsa EN sin quitar la alimentación y mira qué modos fallan.

## Debe verse
- `Tarjeta de … MB` y cuatro líneas `SDMMC 4b 40MHz`, `SDMMC 4b 20MHz`, `SDMMC 1b 20MHz` y `SPI 20MHz`, cada una con `escritura … KB/s  lectura … KB/s  (524288 B)`; valores pendientes de medir en placa.
- Tras pulsar EN con la tarjeta ya en modo SPI: los modos SDMMC dan `no monta` y SPI sí funciona.
