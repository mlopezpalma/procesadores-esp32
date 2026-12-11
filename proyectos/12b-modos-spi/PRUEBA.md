# PRUEBA — 12b-modos-spi

## Material
- El mismo montaje que 12a-transacciones-spi (placa ESP32 y flash W25Q a 3,3 V).
- Opcional: analizador lógico de 8 canales con PulseView.

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| CLK | 18 | 36 | 12 | 6 | 6 | 4 |
| DO (MISO) | 19 | 37 | 13 | 5 | 2 | 0 |
| DI (MOSI) | 23 | 35 | 11 | 7 | 7 | 5 |
| CS | 4 | 34 | 10 | 10 | 18 | 1 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| WP y HOLD | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Opcional: captura CS, SCLK, MOSI y MISO a 8 MHz o más y decodifica con el modo 0 y con el modo 1.

## Debe verse
- `modo 0 (CPOL=0 CPHA=0): EF4018  bien` y `modo 3 (CPOL=1 CPHA=1): EF4018  bien`.
- Los modos 1 y 2 marcados `MAL`, con un identificador desplazado un bit (el valor exacto depende de la memoria).
