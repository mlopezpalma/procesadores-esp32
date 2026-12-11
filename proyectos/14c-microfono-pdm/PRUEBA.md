# PRUEBA — 14c-microfono-pdm

## Material
- Una placa ESP32, S3, C3, C6 o H2 (el S2 no tiene PDM) y un módulo de micrófono PDM.
- Analizador lógico.

## Conexiones
| Pin del módulo | ESP32 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| CLK | 25 | 6 | 5 | 19 | 11 |
| DATA | 33 | 15 | 7 | 21 | 22 |
| SEL (L/R) | GND | GND | GND | GND | GND |
| VDD | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND |

## Pasos
1. `pio run -e esp32s3 -t upload` y `pio device monitor`.
2. Habla cerca del micrófono y compara con el silencio.
3. En C3, C6 o H2, mide con el analizador la frecuencia de CLK (debe ser 1,024 MHz) y, si el nivel no cambia con la voz, invierte el orden de los bits en `leerBloque()`.

## Debe verse
- `PDM: CLK=… DATA=…, filtro del periférico` (ESP32, S3) o `filtro CIC por software` (C3, C6, H2).
- Unas 16 líneas por segundo con el nivel en dBFS, más alto al hablar (pendiente de medir en placa).
