# Prueba en placa — 11b-registro-who-am-i

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo MPU6050 (GY-521) con AD0 a GND.

## Conexiones
| MPU6050 | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| AD0 | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie (115200 baudios, fin de línea «LF»).
2. Mira las lecturas automáticas cada 2 s.
3. Escribe `68 6B 00 w` (despierta el MPU6050) y después `68 3B E`: 14 bytes desde 0x3B.
4. Escribe `69 75 1` (dirección equivocada).

## Debe verse
- `0x68[0x75]: 68` cada 2 s.
- `escritura: codigo 0` y, después, 14 bytes que cambian al mover la placa.
- Con `69`: `0x69[0x75]: sin respuesta (NACK o bus bloqueado)`.
