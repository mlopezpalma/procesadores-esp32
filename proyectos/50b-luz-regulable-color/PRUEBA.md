# PRUEBA — 50b-luz-regulable-color

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- LED con 330 Ω; el LED RGB de la placa (si tu S3 no lo trae en GPIO 48 o 38, solo funcionará el endpoint 1).
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| LED (ánodo, con 330 Ω) | GPIO 4 | GPIO 4 | GPIO 18 | GPIO 10 |
| LED RGB | integrado | integrado (GPIO 8) | integrado (GPIO 8) | integrado (GPIO 8) |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. En la app aparecen dos luces: mueve el brillo de una y el color de la otra.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- `EP1 on=1 nivel=…` y `EP2 … -> R=… G=… B=…`; el LED externo cambia de brillo y el RGB de color.
