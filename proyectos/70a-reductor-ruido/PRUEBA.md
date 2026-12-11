# Prueba en placa — 70a-reductor-ruido

## Material
- ESP32 DevKitC o ESP32-S3-DevKitC-1, módulo INMP441, módulo MAX98357 con altavoz de 4 u 8 Ω.
- Una fuente de ruido estable: un ventilador o ruido blanco del móvil a 1 m.
- Auriculares no: el altavoz debe estar a más de 1 m del micrófono para que no se acople.

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| MIC SCK (BCLK) | GPIO26 | GPIO5 |
| MIC WS | GPIO25 | GPIO6 |
| MIC SD | GPIO33 | GPIO15 |
| AMP BCLK | GPIO27 | GPIO16 |
| AMP LRC | GPIO13 | GPIO17 |
| AMP DIN | GPIO22 | GPIO7 |
| MIC VDD / AMP VIN | 3V3 / 5V | 3V3 / 5V |
| MIC L/R, GND | GND | GND |

## Pasos
1. Enciende el ventilador, graba el programa y no hables durante el primer segundo.
2. Habla a 30 cm del micrófono; pulsa `0`, `p`, `s` y `w` en el monitor y escucha cada modo.
3. Apunta el tiempo por bloque de cada modo en las dos placas.

## Debe verse
- Cada segundo: `… µs por bloque (… % de 16 ms) | ruido … dB | última trama: ruido` cuando callas y `voz` cuando hablas.
- Con `s`, un ruido de fondo con «pitidos» sueltos (ruido musical); con `w`, un fondo más bajo y uniforme.
- Tiempo por bloque: pendiente de medir en placa; debe quedar muy por debajo de 16 000 µs.
