# Prueba en placa — 70d-grabadora-vad

## Material
- ESP32 DevKitC o ESP32-S3-DevKitC-1, INMP441, módulo microSD y una tarjeta FAT32.

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| MIC SCK / WS / SD | GPIO26 / 25 / 33 | GPIO5 / 6 / 15 |
| SD CS | GPIO4 | GPIO10 |
| SD SCK | GPIO18 | GPIO12 |
| SD MISO | GPIO19 | GPIO13 |
| SD MOSI | GPIO23 | GPIO11 |
| MIC VDD y SD VCC | 3V3 | 3V3 |
| MIC L/R, GND | GND | GND |

## Pasos
1. Graba el programa y deja la sala en silencio 5 s.
2. Di tres frases separadas por pausas de 3 s.
3. Pon un ventilador y espera 30 s sin hablar; después habla otra vez.
4. Lleva la tarjeta al PC y escucha los archivos de `/voz`.

## Debe verse
- Una línea `Voz: grabo /voz/NNNN.wav (suelo … dB)` por frase y `Fin: … s guardados`.
- Al encender el ventilador puede salir un archivo con solo ruido; después el suelo sube y deja de grabar (el suelo sube 1,25 dB por segundo).
- Las frases empiezan completas: el medio segundo anterior está en el archivo.
