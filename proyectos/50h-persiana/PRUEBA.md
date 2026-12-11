# PRUEBA — 50h-persiana

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- Módulo de dos relés (o dos LED para probar sin motor).
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| Relé 1 (subir) | GPIO 4 | GPIO 4 | GPIO 18 | GPIO 10 |
| Relé 2 (bajar) | GPIO 5 | GPIO 5 | GPIO 19 | GPIO 11 |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. Pide 50 %, luego 0 % y pulsa «parar» a medio camino.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- Se activa un solo relé cada vez; `Persiana al 50 % cerrada` unos 10 s después de pedir 50 % (con RECORRIDO_MS = 20 s).
