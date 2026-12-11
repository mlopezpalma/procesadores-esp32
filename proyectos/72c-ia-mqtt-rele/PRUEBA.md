# Prueba en placa — 72c-ia-mqtt-rele

## Material
- ESP32-C3 DevKitM-1, un módulo de relé que se active con 3,3 V y Mosquitto en el PC.

## Conexiones
| Relé | ESP32-C3 |
|---|---|
| IN | GPIO4 |
| VCC | 3V3 |
| GND | GND |

## Pasos
1. Crea `include/secretos.h` desde la plantilla, graba y abre el monitor.
2. `mosquitto_sub -t 'libro/#' -v`.
3. `mosquitto_pub -t libro/<id>/rele/set -q 1 -m ON` y después `OFF`.
4. Desenchufa la placa y espera.
5. Vuelve a enchufarla con el relé en ON.

## Debe verse
- `libro/<id>/estado online` retenido, `{"temp":…,"n":…}` cada 30 s y el relé siguiendo las órdenes, con `libro/<id>/rele ON/OFF` retenido.
- Al desenchufar, `offline` tras 1,5 veces el keepalive (pendiente de medir en placa).
- Al volver, la placa arranca con el relé apagado y publica `OFF`: compruébalo, porque el original no restaura el estado (ejercicio del capítulo).
