# Prueba en placa — 66b-time-lapse

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Tarjeta microSD en FAT32 y, en el PC, Python con `camara/requisitos.txt`.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |
| microSD | ranura de la placa | ranura de la placa base | ranura |

## Pasos
1. Sube el programa y abre el monitor.
2. Deja la placa 15 minutos mirando una ventana o un reloj.
3. Copia `/lapso` al PC y ejecuta `python camara/timelapse.py lapso/ lapso.avi --fps 5`.

## Debe verse
- Cada minuto: `/lapso/0000N.jpg: … bytes`, `Despierto … ms` y `A dormir 60 s`.
- Las fotos no salen oscuras (los cuatro fotogramas descartados dan tiempo al AEC).
- `lapso.avi` con tantos fotogramas como fotos. Consumo dormida: pendiente de medir en placa.
