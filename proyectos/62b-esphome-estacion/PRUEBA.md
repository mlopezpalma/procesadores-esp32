# PRUEBA — 62b Estación ambiental con ESPHome

## Material
ESP32 DevKitC; módulo BME280 de 3,3 V.

## Conexiones
| Pin del BME280 | ESP32 |
|---|---|
| VCC | 3V3 |
| GND y SDO | GND |
| SDA | GPIO21 |
| SCL | GPIO22 |

## Pasos
1. En `repo/esphome`, copia `secrets.ejemplo.yaml` como `secrets.yaml`, pon tu WiFi y genera una clave con `openssl rand -base64 32` para esta placa.
2. `esphome run estacion-salon.yaml` con la placa por USB (la primera vez); después, por la red.
3. En Home Assistant: Ajustes → Dispositivos y servicios; la placa aparece descubierta. Pega la misma clave.

## Debe verse
- En el registro: `[D][deficit_vapor]: T=… °C HR=… % -> DPV=… kPa` cada minuto.
- En Home Assistant, el dispositivo «Estación salón» con Temperatura, Humedad, Presión, Punto de rocío, DPV y Señal WiFi.
- Con 25 °C y 50 % de humedad, el DPV ronda 1,6 kPa (pendiente de medir en placa).
