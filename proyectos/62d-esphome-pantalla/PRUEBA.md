# PRUEBA — 62d Pantalla con estados de Home Assistant

## Material
ESP32 DevKitC; OLED SSD1306 de 128 × 64 por I2C (dirección 0x3C); pulsador. Necesita las placas 62b, 62c y 62e funcionando.

## Conexiones
| Señal | ESP32 |
|---|---|
| VCC del OLED | 3V3 |
| GND (OLED y pulsador) | GND |
| SDA | GPIO21 |
| SCL | GPIO22 |
| Pulsador | GPIO4 |

## Pasos
1. En `repo/esphome`, copia `secrets.ejemplo.yaml` como `secrets.yaml`, pon tu WiFi y genera una clave con `openssl rand -base64 32` para esta placa.
2. `esphome run pantalla-entrada.yaml` con la placa por USB (la primera vez); después, por la red.
3. En Home Assistant: Ajustes → Dispositivos y servicios; la placa aparece descubierta. Pega la misma clave.

## Debe verse
- En la integración ESPHome, marca «Permitir que el dispositivo realice acciones de Home Assistant» en las opciones de la placa.
- La OLED muestra la temperatura del salón, el estado de la persiana y «Hay alguien» o «Vacío».
- El pulsador conmuta la luz del salón; la persiana cambia en la pantalla en menos de un segundo (pendiente de medir en placa).
