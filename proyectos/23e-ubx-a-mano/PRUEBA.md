# Prueba en placa — 23e-ubx-a-mano

## Material
- Lo de 23a con un módulo u-blox (NEO-6M o NEO-M8N). El ATGM336H no entiende UBX.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX del GPS → RX del ESP32 | GPIO26 | GPIO18 | GPIO4 | GPIO3 | GPIO2 | GPIO10 |
| RX del GPS ← TX del ESP32 | GPIO27 | GPIO17 | GPIO5 | GPIO10 | GPIO3 | GPIO11 |
| VCC del módulo | 3V3 o 5V (según el módulo) | ídem | ídem | ídem | ídem | ídem |
| GND | GND | GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Quita y vuelve a poner la alimentación del GPS: vuelve a 9600 baudios y 1 Hz, porque la configuración no se ha guardado.

## Debe verse
- `CFG-MSG F0 03: 1` … `F0 05: 1` y `CFG-RATE 5 Hz: 1` (1 = ACK).
- `GGA por segundo: 5` cada segundo.
- Con `FREC_HZ = 10` en un NEO-6M: `CFG-RATE 10 Hz: 0` (NAK) o 5 GGA/s; su hoja de datos limita a 5 Hz. Resultado real: (pendiente de medir en placa).
