# Prueba en placa — 70c-lampara-afe

## Material
- ESP32-S3 con 16 MB de flash y PSRAM octal (ESP32-S3-DevKitC-1 N16R8).
- Dos INMP441 separados unos 4 cm y un LED con 330 Ω (o un MOSFET y una tira de LED).

## Conexiones
| Señal | ESP32-S3 |
|---|---|
| SCK de los dos micrófonos | GPIO5 |
| WS de los dos micrófonos | GPIO6 |
| SD de los dos micrófonos (mismo cable) | GPIO15 |
| L/R del micrófono 1 / del micrófono 2 | GND / 3V3 |
| VDD de los micrófonos | 3V3 |
| LED (ánodo, con 330 Ω) | GPIO4 |

## Pasos
1. Graba el programa y después los modelos, como en el proyecto 69d:
   `esptool.py --chip esp32s3 write_flash 0xC10000 ~/.platformio/packages/framework-arduinoespressif32-libs/esp32s3/esp_sr/srmodels.bin`.
2. Abre el monitor y apunta lo que escriben `afe_config_print` y `print_pipeline`.
3. Di «Hi, ESP», espera «te escucho» y di «turn on the light»; luego «dimmer» y «turn off the light».
4. Repite con la radio puesta a 2 m.

## Debe verse
- La configuración del AFE y su cadena de etapas (pendiente de copiar de la placa al capítulo).
- Cada segundo, `VAD: voz en … de … tramas | … dBFS`; al hablar sube el número de tramas con voz.
- `Orden 0 (p = …): turn on the light` y `Lámpara al 100 %`.
