# PRUEBA — 14b-tonos-max98357

## Material
- Una placa ESP32, un módulo MAX98357 y un altavoz de 4 u 8 Ω.

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| BCLK | 26 | 5 | 5 | 4 | 18 | 10 |
| LRC | 25 | 6 | 6 | 5 | 19 | 11 |
| DIN | 22 | 7 | 7 | 6 | 20 | 12 |
| VIN | 5V | 5V | 5V | 5V | 5V | 5V |
| GND | GND | GND | GND | GND | GND | GND |

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Escribe `1000` e Intro; luego `+` y `-` para el volumen.
3. Con el analizador, comprueba BCLK = 1,4112 MHz y WS = 44,1 kHz.

## Debe verse
- `Tono 440.0 Hz, volumen -12 dB` y un La continuo por el altavoz.
- Al cambiar la frecuencia, el tono cambia sin clics; con `+` y `-`, el volumen sube o baja.
- Si el ESP32 se reinicia al subir el volumen, alimenta el amplificador con una fuente aparte.
