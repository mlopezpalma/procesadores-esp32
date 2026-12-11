# PRUEBA — 49c-nodo

## Material
- ESP32-C6 o ESP32-H2 y una placa con 49b funcionando.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| USB | conector USB | conector USB |

## Pasos
1. Mismo `secretos.h` que 49b. Graba y abre el monitor.
2. Repite con una segunda placa 49c para la red de tres nodos.

## Debe verse
- `Cambio de rol: child` con `Child ID` distinto de 0, y al rato `Cambio de rol: router` con `Child ID 0`.
- `Enviado (ok): 49c n=… t=…` cada 10 s, y la misma línea en el monitor de 49b.
