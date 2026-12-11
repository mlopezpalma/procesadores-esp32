# PRUEBA — 65c-espectro-tft

## Material
- ESP32 o ESP32-S3, un módulo INMP441 y una TFT ST7789 de 240 × 320 por SPI.
- Un móvil con un generador de tonos.

## Conexiones
| Pin del módulo | ESP32 | S3 |
|---|---|---|
| INMP441 SCK / WS / SD | 26 / 25 / 33 | 5 / 6 / 15 |
| TFT SCK | 18 | 12 |
| TFT MOSI | 23 | 11 |
| TFT CS | 4 | 10 |
| TFT DC | 27 | 14 |
| TFT RST | 21 | 21 |
| TFT BL | 32 | 47 |
| VCC / VDD | 3V3 | 3V3 |
| GND y L/R | GND | GND |

## Pasos
1. Carga el programa; la pantalla se pone en negro con barras verdes.
2. Pon tonos de 100 Hz, 1 kHz y 10 kHz con el móvil.

## Debe verse
- 32 barras de 50 Hz a 20 kHz en escala logarítmica, con su pico que cae.
- Cada tono levanta una o dos barras vecinas; en silencio, las barras quedan abajo. Pendiente de medir en placa.
- Si la imagen sale en negativo, cambia `p.invert` en `pantalla.h`.
