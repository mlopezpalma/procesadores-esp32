# Prueba en placa — 67b-filtros-sobel

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Red WiFi y navegador.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |

## Pasos
1. Crea `include/secretos.h`, sube y abre el monitor.
2. Abre `http://<IP>/stream?vista=original`, luego `media`, `sobel` y `bordes` (cierra la anterior: el servidor atiende de una en una).

## Debe verse
- `original`: la escena en grises; `media`: algo más suave; `sobel`: bordes blancos sobre negro; `bordes`: solo blanco o negro.
- Cada 20 fotogramas: `sobel: proceso … us, JPEG … us` (pendiente de medir en placa).
