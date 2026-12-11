# Prueba en placa — 66c-streaming-mjpeg

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Red WiFi de 2,4 GHz y un PC con Python (`camara/requisitos.txt`).

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |
| Antena | la de la placa (o la externa si el puente lo indica) | conecta la antena de la placa | integrada |

## Pasos
1. Crea `include/secretos.h` desde la plantilla, sube y abre el monitor.
2. Abre `http://<IP>/` en el navegador.
3. En el PC: `python camara/ver_stream.py http://<IP>:81/stream`.
4. Prueba también `--opencv` y compara los fotogramas por segundo.

## Debe verse
- `Abre http://192.168.x.y/  (stream en :81/stream)` y, cada 5 s, `fps del stream: …` (pendiente de medir en placa).
- La imagen en vivo en el navegador y en la ventana de OpenCV, con fps y kB/s.
- `http://<IP>/foto` descarga un JPEG mientras el stream sigue.
