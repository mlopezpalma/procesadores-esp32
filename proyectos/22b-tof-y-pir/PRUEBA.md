# Prueba en placa — 22b-tof-y-pir

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo VL53L0X (dirección 0x29) y un PIR HC-SR501 (salida de 3,3 V).

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| SDA del VL53L0X | GPIO21 | GPIO8 | GPIO6 | GPIO6 | GPIO12 |
| SCL del VL53L0X | GPIO22 | GPIO9 | GPIO7 | GPIO7 | GPIO22 |
| VIN del VL53L0X | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| OUT del PIR | GPIO27 | GPIO4 | GPIO4 | GPIO2 | GPIO4 |
| VCC del PIR | 5V | 5V | 5V | 5V | 5V |
| GND de los dos | GND | GND | GND | GND | GND |

## Pasos
1. Pon el retardo del PIR al mínimo y el disparo en modo repetible (puente H).
2. Sube el programa; espera un minuto sin moverte delante del PIR.
3. Pasa por delante y quédate a varias distancias del láser.

## Debe verse
- `PIR: presencia; láser en marcha` al entrar y `PIR: nadie; láser parado` al salir.
- Mientras hay presencia, unas 30 distancias por segundo en mm (presupuesto de 33 ms). Precisión frente a la cinta: (pendiente de medir en placa).
