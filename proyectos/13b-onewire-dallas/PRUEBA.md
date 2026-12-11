# PRUEBA — 13b-onewire-dallas

## Material
- El mismo montaje que 13a-onewire-software. No hay entorno para el ESP32-H2.

## Conexiones
| Pin del sensor | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| GND | GND | GND | GND | GND | GND |
| DQ | 4 | 4 | 4 | 4 | 6 |
| VDD | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| 4,7 kΩ | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 |

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Compara las ROM con las que imprime 13a: deben ser las mismas.

## Debe verse
- `N sensores; parásitos: no` y una línea por sensor con su dirección.
- Cada 750 ms, una línea `0: … °C  1: … °C  (espera 750 ms)` (pendiente de medir en placa).
- `sin respuesta` en un sensor desconectado (la biblioteca devuelve −127).
