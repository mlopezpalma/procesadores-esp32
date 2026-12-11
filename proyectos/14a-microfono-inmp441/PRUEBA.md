# PRUEBA — 14a-microfono-inmp441

## Material
- Una placa ESP32 de cualquier variante y un módulo INMP441.
- Un móvil con una aplicación generadora de tonos (para el pico del espectro).

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| SCK | 26 | 5 | 5 | 4 | 18 | 10 |
| WS | 25 | 6 | 6 | 5 | 19 | 11 |
| SD | 33 | 8 | 15 | 7 | 21 | 22 |
| L/R | GND | GND | GND | GND | GND | GND |
| VDD | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |

## Pasos
1. `pio run -e esp32s3 -t upload` (o el entorno de tu placa) y `pio device monitor`.
2. Deja la sala en silencio diez segundos y anota el nivel.
3. Pon un tono de 1000 Hz con el móvil a unos 20 cm y anota el nivel y el pico.
4. Repite con 2000 Hz.

## Debe verse
- `INMP441: BCLK=… WS=… SD=…, 16000 Hz` y unas 31 líneas por segundo.
- En silencio, un nivel bajo y estable; con el tono, el nivel sube y `pico` vale 1000 ± 31 Hz (y 2000 ± 31 Hz). Valores pendientes de medir en placa.
- Si el nivel no cambia al hablar: L/R, SD o el canal están mal (tabla de fallos del capítulo).
