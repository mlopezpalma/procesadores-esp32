# Prueba en placa — 47b-bombilla-tres-endpoints

## Material
- Un ESP32-C6 o ESP32-H2, dos LED con 330 Ω y un LED RGB de cátodo común con tres resistencias de 330 Ω.
- Un coordinador: el interruptor 47c, el 48a o Zigbee2MQTT/ZHA.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| LED on/off (endpoint 10) | GPIO22 | GPIO22 |
| LED regulable (endpoint 11) | GPIO0 | GPIO0 |
| Rojo, verde y azul (endpoint 12) | GPIO1, GPIO2, GPIO3 | GPIO1, GPIO2, GPIO3 |
| Cátodos | GND | GND |

## Pasos
1. Abre la red del coordinador y sube el programa.
2. Pulsa BOOT brevemente: el LED del endpoint 10 cambia.
3. Desde Zigbee2MQTT o ZHA, enciende, regula y cambia el color de cada endpoint.
4. Mantén BOOT 3 s: reinicio de fábrica; la placa busca red otra vez.

## Debe verse
- `En la red: endpoints 10 (on/off), 11 (regulable) y 12 (color)`.
- El LED de cada endpoint obedece solo a las órdenes de su endpoint.
