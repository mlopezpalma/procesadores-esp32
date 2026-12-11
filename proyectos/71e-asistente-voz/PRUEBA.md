# Prueba en placa — 71e-asistente-voz

## Material
- Una placa con WiFi (ESP32, S2, S3, C3 o C6), un INMP441, un MAX98357 con altavoz de 4 u 8 Ω y un pulsador.
- Un PC con la pasarela arrancada con `--whisper` (transcripción local) y un sintetizador (por ejemplo, espeak-ng).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| BCLK (MIC SCK y AMP BCLK) | GPIO26 | GPIO5 | GPIO5 | GPIO4 | GPIO18 |
| WS (MIC WS y AMP LRC) | GPIO25 | GPIO6 | GPIO6 | GPIO5 | GPIO19 |
| DOUT (AMP DIN) | GPIO22 | GPIO7 | GPIO7 | GPIO6 | GPIO20 |
| DIN (MIC SD) | GPIO33 | GPIO8 | GPIO15 | GPIO7 | GPIO21 |
| Pulsador para hablar | GPIO27 | GPIO4 | GPIO4 | GPIO3 | GPIO2 |
| MIC VDD / AMP VIN | 3V3 / 5V | 3V3 / 5V | 3V3 / 5V | 3V3 / 5V | 3V3 / 5V |
| MIC L/R, GND | GND | GND | GND | GND | GND |

## Pasos
1. Rellena `include/secretos.h` con la IP del PC y el token `cambia-esto-3`; graba y abre el monitor.
2. Mantén pulsado el botón, di «¿Qué hora es en Tokio?» y suelta.
3. Pulsa y suelta sin hablar.

## Debe verse
- `Grabando...`, `… s grabados`, `HTTP 200 en … ms` y la respuesta por el altavoz (tiempo de ida y vuelta pendiente de medir en placa).
- Sin hablar: `HTTP 422` y `{"error": "solo hay silencio"}`; si el nivel queda justo, ajusta `DESPLAZA`.
