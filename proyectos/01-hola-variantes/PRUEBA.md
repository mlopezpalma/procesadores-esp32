# Prueba en placa — 01-hola-variantes

## Material
- Una placa de cualquier variante (ESP32, S2, S3, C3, C6 o H2) y un cable USB de datos.

## Conexiones
| Pin | Conexión |
|---|---|
| — | Solo el cable USB (en S3 y C6, al conector del conversor USB-serie) |

## Pasos
1. `pio run -e <entorno> -t upload` con el entorno de la placa.
2. `pio device monitor -e <entorno>` y pulsa EN para ver la salida desde el principio.

## Debe verse
- «Modelo» con la variante correcta y «Núcleos», «WiFi», «BLE», «BT clásico» y «802.15.4» iguales que en la tabla de variantes del capítulo 1.
- «Núcleo: Arduino-ESP32 3.3.13, ESP-IDF v5.5.…».
- Cada 5 s, «Funcionando desde hace N s» con N creciente, sin volver a 0.
