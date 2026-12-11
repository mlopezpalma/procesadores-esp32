# PRUEBA — 65g-wav-en-la-sd

## Material
- ESP32 o ESP32-S3, INMP441, MAX98357 con altavoz y un módulo microSD con una tarjeta FAT32.
- Un archivo `musica.mp3` copiado en la raíz de la tarjeta.

## Conexiones
| Pin del módulo | ESP32 | S3 |
|---|---|---|
| INMP441 SCK / WS / SD | 26 / 25 / 33 | 5 / 6 / 15 |
| MAX98357 BCLK / LRC / DIN | 27 / 13 / 22 | 16 / 17 / 7 |
| microSD CS | 4 | 10 |
| microSD SCK | 18 | 12 |
| microSD MISO | 19 | 13 |
| microSD MOSI | 23 | 11 |
| VCC / VDD | 3V3 (MAX98357 a 5V) | 3V3 (MAX98357 a 5V) |
| GND y L/R | GND | GND |

## Pasos
1. Carga el programa con la tarjeta puesta.
2. `g`: habla 10 s. `w`: escucha la grabación. `m`: escucha el MP3.
3. Lleva la tarjeta al PC y abre `grabacion.wav`.

## Debe verse
- `grabados 320000 bytes`, y el archivo de 320 044 bytes en el PC.
- La grabación y el MP3 suenan; `fin` al acabar cada uno. Pendiente de probar en placa.
