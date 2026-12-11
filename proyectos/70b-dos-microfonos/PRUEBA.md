# Prueba en placa — 70b-dos-microfonos

## Material
- ESP32 DevKitC o ESP32-S3-DevKitC-1, dos módulos INMP441 pegados a una regla con los centros de sus agujeros a 4 cm, un MAX98357 con altavoz.
- Un móvil que reproduzca voz o un tono de 1 kHz.

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| SCK de los dos micrófonos | GPIO26 | GPIO5 |
| WS de los dos micrófonos | GPIO25 | GPIO6 |
| SD de los dos micrófonos (mismo cable) | GPIO33 | GPIO15 |
| AMP BCLK / LRC / DIN | GPIO27 / 13 / 22 | GPIO16 / 17 / 7 |
| L/R del micrófono 1 | GND | GND |
| L/R del micrófono 2 | 3V3 | 3V3 |
| VDD de los micrófonos / AMP VIN | 3V3 / 5V | 3V3 / 5V |

## Pasos
1. Pon el móvil a 1 m, de frente a la regla (0°); anota el ángulo que escribe el monitor.
2. Muévelo a la derecha del micrófono 2 (unos +60°) y después a la izquierda.
3. Pulsa `h` y gira el haz con `+` y `−` hacia el móvil y en contra; escucha la diferencia.
4. Pon un ventilador junto al micrófono 2, habla junto al micrófono 1 y compara `d` con `n`.

## Debe verse
- `Modo h | voz desde +0° …` de frente y un ángulo del mismo signo que el lado del móvil (la resolución real es grosera: pendiente de medir en placa).
- Con el haz en contra, el tono de 1 kHz baja poco: con 4 cm el par apenas es directivo por debajo de 2 kHz (lo explica el capítulo).
- En `n` el ventilador baja de forma audible tras unos segundos de adaptación.
