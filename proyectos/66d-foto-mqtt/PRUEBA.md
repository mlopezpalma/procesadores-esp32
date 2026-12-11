# Prueba en placa — 66d-foto-mqtt

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Mosquitto en el PC y Python con `camara/requisitos.txt`.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |

## Pasos
1. Crea `include/secretos.h` (WiFi y broker), sube y abre el monitor.
2. En el PC: `python camara/recibir_fotos.py --broker 127.0.0.1 --ver`.
3. Dispara a mano: `mosquitto_pub -t libro/<id>/camara/disparar -m 1`.

## Debe verse
- `MQTT: conectado` y `Foto publicada: {"bytes":…,"ancho":640,"alto":480,"id":…}` cada 30 s y con cada disparo.
- En el PC, `<id>: 2026…jpg (… bytes)` y la foto en una ventana; el archivo en `fotos/<id>/`.
