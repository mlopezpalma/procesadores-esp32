# PRUEBA — 12d-memoria-dma

## Material
- El mismo montaje que 12a-transacciones-spi (placa ESP32 y flash W25Q a 3,3 V).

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
2. Graba la memoria con algo conocido (por ejemplo, con un ejercicio del capítulo) para que la suma no sea la de una memoria borrada.

## Debe verse
- `4096 B en … us (… MB/s), suma=…`: el tiempo teórico a 20 MHz es de unos 1640 µs; el medido es algo mayor (pendiente de medir en placa).
- `64 KB en … us` con un caudal parecido al de un bloque, porque la suma se hace mientras el DMA trae el siguiente.
- Si la memoria está borrada, la suma de 4096 B vale 1044480 (4096 × 255).
