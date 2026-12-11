# PRUEBA — 65a-ecualizador

## Material
- ESP32 o ESP32-S3, un módulo INMP441, un módulo MAX98357 y un altavoz de 4 u 8 Ω.
- Auriculares cerrados o distancia entre micrófono y altavoz (si no, se acopla).

## Conexiones
| Pin del módulo | ESP32 | S3 |
|---|---|---|
| INMP441 SCK | 26 | 5 |
| INMP441 WS | 25 | 6 |
| INMP441 SD | 33 | 15 |
| INMP441 L/R y GND | GND | GND |
| INMP441 VDD | 3V3 | 3V3 |
| MAX98357 BCLK | 27 | 16 |
| MAX98357 LRC | 13 | 17 |
| MAX98357 DIN | 22 | 7 |
| MAX98357 VIN | 5V | 5V |
| MAX98357 GND | GND | GND |

## Pasos
1. Carga el programa y abre el monitor serie.
2. Habla cerca del micrófono con el altavoz lejos; escucha.
3. Prueba `g 9 -12` (quita los 16 kHz), `g 3 12` (sube los 250 Hz), `n` (notch) y `v -6`.

## Debe verse
- `65a: 48000 Hz, bloque 128, DMA 3 x 128` y cada 2 s la carga del audio (unos pocos por ciento; pendiente de medir en placa).
- Se oye la voz con un retardo inapreciable al hablar (unos 13 ms calculados).
- Si se acopla (pitido creciente), aleja el altavoz o baja el volumen.
