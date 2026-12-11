# Prueba en placa — 67c-movimiento

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| LED de aviso | LED rojo de la placa (GPIO33, activo a nivel bajo) | LED de usuario (GPIO21) | LED (GPIO3, drenador abierto) |
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |

## Pasos
1. Sube el programa y deja la cámara quieta mirando una habitación.
2. Pasa la mano por delante a 1 m.
3. Deja la cámara quieta un minuto sin nada que se mueva.

## Debe verse
- Con la mano: el LED se enciende y salen líneas `MOVIMIENTO: … px en (x0,y0)-(x1,y1), centro (…) | dif … us, manchas … us`.
- Sin movimiento: ninguna línea (o muy pocas si parpadea una luz). Tiempos pendientes de medir en placa.
