# PRUEBA — 12a-transacciones-spi

## Material
- Una placa ESP32 de cualquier variante del libro.
- Un módulo de flash SPI W25Q (W25Q32, W25Q64 o W25Q128) a 3,3 V.
- Cables cortos (menos de 15 cm).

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
1. `pio run -e esp32 -t upload` (cambia el entorno según tu placa).
2. `pio device monitor`.
3. Desconecta el cable de MISO con el programa en marcha y vuelve a conectarlo.

## Debe verse
- Cada 2 s: `JEDEC: EF 40 18  -> fabricante 0xEF, 16384 KB` (W25Q128; la W25Q64 da `EF 40 17` y 8192 KB).
- `Estado: 0x00 (ocupada=0)` y 16 bytes de la dirección 0 (`FF` si la memoria está borrada).
- Sin MISO: `FF FF FF  -> MISO al aire o memoria sin alimentar`.
