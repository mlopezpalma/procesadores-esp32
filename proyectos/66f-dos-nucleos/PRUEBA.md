# Prueba en placa — 66f-dos-nucleos

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Red WiFi y un PC con Python (`camara/requisitos.txt`).

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |

## Pasos
1. Crea `include/secretos.h`, sube y abre el monitor.
2. Ejecuta `python camara/ver_stream.py http://<IP>/stream` durante un minuto.
3. Cambia `DOS_NUCLEOS` a `false`, vuelve a subir y repite.

## Debe verse
- `Fotograma de 76800 bytes; dos núcleos` (307 200 en el S3, que usa VGA).
- Cada 5 s: `captura … fps (… us) | compresión … us, envío … us, … fps`. Apunta las dos versiones (pendiente de medir en placa).
