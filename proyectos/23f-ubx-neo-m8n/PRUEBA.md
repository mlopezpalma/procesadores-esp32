# Prueba en placa — 23f-ubx-neo-m8n

## Material
- Lo de 23a con un NEO-M8N (en un NEO-6M la biblioteca funciona, pero el módulo se queda en 5 Hz).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX del GPS → RX del ESP32 | GPIO26 | GPIO18 | GPIO4 | GPIO3 | GPIO2 | GPIO10 |
| RX del GPS ← TX del ESP32 | GPIO27 | GPIO17 | GPIO5 | GPIO10 | GPIO3 | GPIO11 |
| VCC del módulo | 3V3 o 5V (según el módulo) | ídem | ídem | ídem | ídem | ídem |
| GND | GND | GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y espera al fijo.
2. Escribe `a` para activar el ahorro de energía y `a` otra vez para quitarlo. Si tienes un medidor USB o un INA219 (proyecto 23h), mide la corriente del módulo en cada caso.

## Debe verse
- `Frecuencia de navegación: 10 Hz` y `PVT por segundo: 10,0` cada 5 s.
- Una línea por segundo con el tipo de fijo (3 = 3D), satélites, posición, velocidad y rumbo.
- `Ahorro de energía sí: aceptado`. Corriente con y sin ahorro: (pendiente de medir en placa).
