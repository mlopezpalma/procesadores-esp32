# Prueba en placa — 68d-fomo-objetos

## Material
- Una ESP32-CAM (entorno `esp32`) o una ESP32-S3-EYE (entorno `esp32s3`).
- Una hoja con discos negros macizos y anillos de 1–2 cm, impresos sobre fondo blanco.

## Conexiones
| Pin del módulo | ESP32-CAM | ESP32-S3-EYE |
|---|---|---|
| Cámara | integrada | integrada |

## Pasos
1. Sube el programa y abre el monitor serie a 115 200 baudios.
2. Anota la autoprueba.
3. Pon la hoja a una distancia a la que cada objeto ocupe de 8 a 16 píxeles de los 96 (unos 10–20 cm, según la lente).

## Debe verse
- Autoprueba: `red_int8: 6 iguales`; en TFLite Micro, iguales o a ±1.
- Una línea por imagen con `N objetos (… ms)` y cada objeto con su clase y su centro (x, y) en píxeles.
- Con objetos reales el modelo, entrenado con imágenes sintéticas, fallará más que en el PC: anótalo (pendiente de medir en placa).
