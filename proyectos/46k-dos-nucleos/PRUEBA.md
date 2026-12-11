# PRUEBA — 46k-dos-nucleos

## Material
- Placa ESP32 o ESP32-S3; potenciómetro de 10 kΩ; PC con Python y bleak o móvil con nRF Connect.

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| Cursor del potenciómetro | GPIO 34 | GPIO 1 |
| Extremos | 3V3 y GND | 3V3 y GND |

## Pasos
1. Graba y abre el monitor.
2. Conéctate desde nRF Connect y activa las notificaciones de `…0006`.
3. Escribe `n1` y anota 30 s de líneas; escribe `n0` y anota otros 30 s.

## Debe verse
- Diez notificaciones de 200 B por segundo.
- Cada segundo: `núcleo N: peor error NN µs, N muestras tarde`.
- Con la tarea en el núcleo 1 el peor error debe ser menor que en el 0, donde compite con la pila BLE: (pendiente de medir en placa).
