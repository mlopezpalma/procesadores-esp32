# Prueba en placa — 74a-sensor-habitacion

## Material
- ESP32-H2 (o C6) con un módulo AHT20, un contacto reed con su imán, una resistencia de 1 MΩ y dos condensadores de 100 nF; para la batería, una celda LiPo, un regulador de 3,3 V y dos resistencias de 1 MΩ.
- La red Zigbee del capítulo: adaptador USB coordinador con Zigbee2MQTT (`infra/domotica`) y, mejor, la luz 74b ya unida como router.

## Conexiones
| Señal | H2 | C6 |
|---|---|---|
| AHT20 SDA / SCL | 10 / 11 | 10 / 11 |
| Reed (a GND, pull-up de 1 MΩ y 100 nF) | 12 | 3 |
| Divisor de batería | 1 | 1 |

## Pasos
1. Borra la flash (`pio run -t erase`) y sube el programa.
2. Abre la red con `python -m domotica.instalar --host <servidor>`; el sensor se une y queda como `dormitorio/sensor`.
3. Abre y cierra la ventana (separa el imán) y mira `mosquitto_sub -t 'zigbee2mqtt/dormitorio/sensor' -v`.
4. Mide el tiempo despierto que imprime el monitor y la corriente dormido (pendiente de medir en placa).

## Debe verse
- Cada 5 min, un estado con `temperature`, `humidity`, `battery` y `contact`.
- Al separar el imán, `contact: false` en uno o dos segundos (lo que tarda en despertar y reengancharse), sin esperar al siguiente periodo.
- Monitor: `T 21.30 HR 48.2 bat 87 % ventana cerrada confirmado` y `despierto … ms; a dormir`.
