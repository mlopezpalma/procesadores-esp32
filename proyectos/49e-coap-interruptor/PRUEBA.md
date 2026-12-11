# PRUEBA — 49e-coap-interruptor

## Material
- ESP32-C6 o ESP32-H2 y una o dos lámparas 49d en la red de 49b.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Pulsador | BOOT (GPIO 9) de la placa | BOOT (GPIO 9) |

## Pasos
1. Mismo `secretos.h`. Graba, espera a que se una y pulsa BOOT varias veces.

## Debe verse
- `PUT luz=1 a ff03::abcd: enviado` y, en todas las lámparas, `Luz encendida`.
- Si pulsas antes de unirse: `Aún no estoy en la red`.
