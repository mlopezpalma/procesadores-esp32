# Prueba en placa — 72e-ia-modbus-sdm120

## Material
- ESP32-C6 DevKitC-1, un módulo MAX3485 de 3,3 V y un contador Eastron SDM120 (o el esclavo Modbus simulado del capítulo de Modbus RTU).

## Conexiones
| MAX3485 | ESP32-C6 |
|---|---|
| RO | GPIO6 |
| DI | GPIO7 |
| RE y DE (unidos) | GPIO3 |
| VCC / GND | 3V3 / GND |
| A / B | A / B del SDM120 |

## Pasos
1. Configura el SDM120 a 2400 baudios, 8N1 y dirección 1 (o el simulador igual).
2. Graba y abre el monitor.
3. Desconecta el bus A/B con el programa en marcha.
4. Con un osciloscopio o un LED, mira GPIO1 mientras el programa pregunta.

## Debe verse
- Cada 5 s, tensión, corriente y potencia con sus unidades (valores pendientes de medir en placa).
- Sin bus, tres líneas `Error en magnitud …` con el texto del plazo agotado.
- GPIO1 quieto. Con el original arreglado solo en los dos errores de compilación, GPIO1 conmuta con cada petición (pendiente de comprobar en placa).
