# Prueba en placa — 22d-ld2410-uart

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un radar HLK-LD2410 (B o C) y una fuente de 5 V que dé más de 200 mA (lo pide la hoja de datos).

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| TX del radar → RX del ESP32 | GPIO26 | GPIO18 / GPIO4 | GPIO4 / GPIO6 | GPIO10 |
| RX del radar ← TX del ESP32 | GPIO27 | GPIO17 / GPIO5 | GPIO5 / GPIO7 | GPIO11 |
| VCC (5 V) | 5V (VIN) | 5V | 5V | 5V |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Muévete delante del radar a 1, 2 y 4 m; luego quédate sentado y quieto.
3. Envía `b` (modo básico) y `i` (modo ingeniería).

## Debe verse
- Al arrancar: `orden 0x00FF: ACK`, `orden 0x0062: ACK` y `orden 0x00FE: ACK`.
- Dos líneas por segundo con el estado (`en movimiento`, `en reposo`, `ambos` o `nadie`), distancias en cm y energías.
- En modo ingeniería, las energías de las puertas 0 a 8; la puerta con más energía es la de tu distancia dividida por 0,75 m. Valores: (pendiente de medir en placa).
