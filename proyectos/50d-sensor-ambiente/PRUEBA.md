# PRUEBA — 50d-sensor-ambiente

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- Módulo BME280 (dirección 0x76, SDO a GND).
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO 8 | GPIO 6 | GPIO 6 | GPIO 12 |
| SCL | GPIO 9 | GPIO 7 | GPIO 7 | GPIO 22 |
| VCC / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. Mira la temperatura y la humedad en la app; sopla sobre el sensor.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- `T=… °C  HR=… %` cada 30 s, y los mismos valores (redondeados) en la app.
