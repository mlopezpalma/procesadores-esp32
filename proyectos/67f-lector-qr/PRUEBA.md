# Prueba en placa — 67f-lector-qr

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Un QR impreso o en el móvil (por ejemplo, el de `python/vision/imagenes/qr.pgm`).

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |

## Pasos
1. Sube el programa y abre el monitor.
2. Acerca el QR hasta que ocupe un tercio de la imagen; gíralo y aléjalo.

## Debe verse
- `quirc 1.2 listo`.
- `QR v4: https://github.com/mlopezpalma/procesadores-esp32` una vez (y cada 3 s si sigue delante).
- Cada 5 s: `localizar … ms, decodificar … ms, N QR` (pendiente de medir en placa).
