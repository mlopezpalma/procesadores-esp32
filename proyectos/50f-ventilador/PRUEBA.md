# PRUEBA — 50f-ventilador

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- MOSFET de canal N de puerta lógica (AO3400A), diodo 1N5819, resistencias de 100 Ω y 100 kΩ y un ventilador de 5 V.
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| Puerta (con 100 Ω) | GPIO 4 | GPIO 4 | GPIO 18 | GPIO 10 |
| Ventilador + | 5V | 5V | 5V | 5V |
| Fuente del MOSFET | GND | GND | GND | GND |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. Cambia el modo (bajo, medio, alto) y el porcentaje desde la app.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- `Modo … , … % -> ciclo …/1023` y el ventilador cambia de velocidad.
