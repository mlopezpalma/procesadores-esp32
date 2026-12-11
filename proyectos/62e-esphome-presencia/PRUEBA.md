# PRUEBA — 62e Presencia con el LD2410 y ESPHome

## Material
ESP32 DevKitC; radar HLK-LD2410 (o LD2410B/C).

## Conexiones
| Pin del LD2410 | ESP32 |
|---|---|
| VCC | 5V |
| GND | GND |
| TX | GPIO26 |
| RX | GPIO27 |

## Pasos
1. En `repo/esphome`, copia `secrets.ejemplo.yaml` como `secrets.yaml`, pon tu WiFi y genera una clave con `openssl rand -base64 32` para esta placa.
2. `esphome run presencia-salon.yaml` con la placa por USB (la primera vez); después, por la red.
3. En Home Assistant: Ajustes → Dispositivos y servicios; la placa aparece descubierta. Pega la misma clave.

## Debe verse
- Presencia, En movimiento y Quieto como sensores binarios; tres distancias en cm.
- Al salir de la habitación, Presencia pasa a «Despejado» tras el tiempo de «Tiempo sin presencia».
- Con «Modo ingeniería», aparecen las energías de cada puerta (capítulo de distancia y radar).
