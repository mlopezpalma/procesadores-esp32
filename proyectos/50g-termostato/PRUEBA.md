# PRUEBA — 50g-termostato

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- BME280 y módulo de relé (o un LED en su lugar).
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO 8 | GPIO 6 | GPIO 6 | GPIO 12 |
| SCL | GPIO 9 | GPIO 7 | GPIO 7 | GPIO 22 |
| Relé IN | GPIO 5 | GPIO 5 | GPIO 19 | GPIO 11 |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. Sube la consigna por encima de la temperatura medida y bájala después.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- `T=… consigna=… modo=calor caldera=1` al subirla y `caldera=0` al bajarla, con 0,3 °C de histéresis.
