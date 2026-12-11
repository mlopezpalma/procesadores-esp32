# PRUEBA — 50e-contacto-presencia

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- Interruptor reed con imán y sensor PIR HC-SR501.
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| Reed (otro extremo a GND) | GPIO 4 | GPIO 4 | GPIO 18 | GPIO 10 |
| PIR OUT | GPIO 5 | GPIO 5 | GPIO 19 | GPIO 11 |
| PIR VCC / GND | 5V / GND | 5V / GND | 5V / GND | 5V / GND |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. Acerca y aleja el imán; muévete delante del PIR.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- `Puerta cerrada`/`abierta` y `Ocupación 1`/`0`, y los dos sensores en la app.
