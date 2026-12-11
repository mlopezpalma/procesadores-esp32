# PRUEBA — 65d-espectro-web

## Material
- ESP32 o ESP32-S3, un módulo INMP441 y una red WiFi de 2,4 GHz.

## Conexiones
| Pin del módulo | ESP32 | S3 |
|---|---|---|
| SCK | 26 | 5 |
| WS | 25 | 6 |
| SD | 33 | 15 |
| L/R y GND | GND | GND |
| VDD | 3V3 | 3V3 |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y pon tu red.
2. Carga el programa; el monitor dice `Abre http://<IP>/`.
3. Abre esa dirección en el navegador del PC o del móvil.

## Debe verse
- La página con «en vivo» y 32 barras que se mueven unas 20 veces por segundo.
- Con dos navegadores a la vez, los dos se mueven igual. Pendiente de medir en placa.
