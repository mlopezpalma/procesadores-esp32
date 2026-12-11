# PRUEBA — 53c-ethernet-y-wifi

## Material
- Una WT32-ETH01, una ESP32-POE o una T-ETH-Lite, cable de red y una red WiFi en la misma LAN.
- Un broker MQTT (Mosquitto, capítulo de infraestructura) y `mosquitto_sub` en el PC.

## Conexiones
| Placa | Entorno |
|---|---|
| WT32-ETH01 | `wt32eth01` |
| ESP32-POE | `esp32poe` |
| T-ETH-Lite | `tethlite` |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `secretos.h` con tu WiFi y tu broker.
2. En el PC: `mosquitto_sub -h <broker> -t 'libro/esp-doble/#' -v`.
3. Graba, espera a ver mensajes y desenchufa el cable. Espera, y vuelve a enchufarlo.

## Debe verse
- `Ruta por defecto: cable` y mensajes `{"por":"cable",…}` cada 5 s.
- Al desenchufar: `Ruta por defecto: WiFi` y, al reconectar MQTT, `libro/esp-doble/conmutacion {"sin_red_ms":…,"por":"WiFi"}`. El tiempo está pendiente de medir en placa.
- Al enchufar: vuelve a `cable`.
