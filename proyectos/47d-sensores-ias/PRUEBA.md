# Prueba en placa — 47d-sensores-ias

## Material
- Un C6 o H2, un contacto reed con su imán, un PIR HC-SR501 y un módulo SW-420.
- Un coordinador que haga de CIE de IAS: ZHA o Zigbee2MQTT (el 48a no inscribe zonas IAS).

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Reed (el otro extremo a GND) | GPIO2 | GPIO2 |
| OUT del PIR | GPIO3 | GPIO3 |
| DO del SW-420 | GPIO22 | GPIO22 |
| VCC del PIR | 5V | 5V |
| VCC del SW-420 | 3V3 | 3V3 |

## Pasos
1. Abre la red en ZHA o Z2M y sube el programa.
2. Espera a `Zonas IAS: contacto inscrita, vibración inscrita`.
3. Separa el imán, pasa la mano delante del PIR y golpea la mesa.

## Debe verse
- `Puerta abierta` / `Puerta cerrada`, `Presencia sí/no` y `Vibración sí/no` en el monitor.
- Los mismos cambios en Home Assistant o en Zigbee2MQTT.
- Tras reiniciar, la inscripción se restaura sin pedirla otra vez.
