# Prueba en placa — 36d-cores3-autodetect

## Material
- M5Stack CoreS3 y cable USB-C.

## Conexiones
| Señal | GPIO (LovyanGFX, autodetección) |
|---|---|
| SPI de la pantalla MOSI / SCLK / CS | 37 / 36 / 3 |
| DC (compartido con MISO) | 35 |
| Táctil FT6336 SDA / SCL / INT | 12 / 11 / 21 |
| Reset de la pantalla y luz | por el AW9523 y el AXP2101 (I2C) |

## Pasos
1. Sube el programa y abre el monitor.
2. Dibuja con el dedo; desliza arriba o abajo para borrar.

## Debe verse
- `Placa detectada: …` con el número de `board_M5StackCoreS3` en `boards.hpp` de LovyanGFX.
- `320 × 240: … fotogramas/s` (pendiente de medir en placa; el ideal del libro a 40 MHz es ≈ 32,6 fps).
- El trazo verde bajo el dedo.
