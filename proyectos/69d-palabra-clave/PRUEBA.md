# Prueba en placa — 69d-palabra-clave

## Material
- Un ESP32-S3 con 16 MB de flash y PSRAM octal (por ejemplo, ESP32-S3-DevKitC-1 N16R8).
- Un micrófono INMP441, un LED y una resistencia de 330 Ω.

## Conexiones
| Pin del módulo | ESP32-S3 |
|---|---|
| INMP441 SCK | GPIO5 |
| INMP441 WS | GPIO6 |
| INMP441 SD | GPIO15 |
| INMP441 L/R y GND | GND |
| INMP441 VDD | 3V3 |
| LED (ánodo, con 330 Ω) | GPIO4 |

## Pasos
1. Sube el programa.
2. Graba los modelos en la partición `model` (0xC10000 en `esp_sr_16.csv`):
   `esptool.py --chip esp32s3 write_flash 0xC10000 ~/.platformio/packages/framework-arduinoespressif32-libs/esp32s3/esp_sr/srmodels.bin`
3. Abre el monitor serie. Di «Hi, ESP» a 0,5–1 m y después «Turn on the light».

## Debe verse
- `Palabra clave: te escucho` tras «Hi, ESP».
- `Orden 0 (frase …): enciendo` y el LED encendido; con «Turn off the light», `apago`.
- Si pasan unos segundos sin orden, `Nada en el plazo…`.
- Aciertos sobre 20 intentos y falsas activaciones en 10 minutos de conversación: (pendiente de medir en placa).
