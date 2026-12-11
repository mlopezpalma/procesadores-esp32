# Prueba en placa — 68b-personas-tflm

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie (entorno `esp32`), o una ESP32-S3-EYE (entorno `esp32s3`). Para la XIAO ESP32S3 Sense, añade `-DCAMARA_XIAO` a `build_flags`.

## Conexiones
| Pin del módulo | ESP32-CAM | ESP32-S3-EYE |
|---|---|---|
| Cámara | integrada (pines en `camara.h`) | integrada |

## Pasos
1. Sube el programa y abre el monitor serie a 115 200 baudios.
2. Apunta la cámara a una pared vacía durante 10 s y después ponte delante a 1–2 m.
3. Anota el tiempo por inferencia y la arena usada.

## Debe verse
- `Modelo: 300568 bytes; arena usada: … bytes` (arena: pendiente de medir en placa).
- Con la pared, `persona` por debajo del 60 % y `no`; contigo delante, por encima y `SÍ` en la mayoría de las líneas.
- Tiempo por inferencia: (pendiente de medir en placa); Espressif publica ≈ 54 ms en el S3 y ≈ 380 ms en el ESP32, con ESP-NN.
