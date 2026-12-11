# Prueba en placa — 70e-intercomunicador

## Material
- Dos placas iguales (ESP32 o ESP32-S3), cada una con un INMP441, un MAX98357 y un altavoz, y un router WiFi.

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| MIC SCK / WS / SD | GPIO26 / 25 / 33 | GPIO5 / 6 / 15 |
| AMP BCLK / LRC / DIN | GPIO27 / 13 / 22 | GPIO16 / 17 / 7 |
| MIC VDD / AMP VIN | 3V3 / 5V | 3V3 / 5V |
| MIC L/R, GND | GND | GND |

## Pasos
1. Crea `include/secretos.h` en cada placa con la IP de la otra (fíjalas en el router).
2. Pon las estaciones en habitaciones distintas, el altavoz a 20 cm del micrófono.
3. Habla en A con el AEC quitado (`a` en el monitor de B) y luego puesto: escucha en A tu propio eco.
4. Habla a la vez en las dos estaciones (doble habla).

## Debe verse
- Cada segundo: `AEC sí | atenuación … dB | doble habla … % | cola … | perdidos …`.
- Sin AEC, en A se oye el eco de lo que dijiste, retrasado; con AEC baja tras unos segundos (atenuación pendiente de medir en placa).
- Si no baja, ajusta `RETARDO_ECO` hasta que la atenuación sea máxima (el retardo real del DMA y del aire es pendiente de medir en placa).
