# PRUEBA — 64e-suavizado-acelerometro

## Material
- Un módulo MPU6050 (GY-521) y una placa de cualquier variante.

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| SDA | 21 | 8 | 8 | 6 | 6 | 12 |
| SCL | 22 | 9 | 9 | 7 | 7 | 22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND y AD0 | GND | GND | GND | GND | GND | GND |

## Pasos
1. Carga el programa y abre el trazador serie.
2. Deja el sensor quieto y plano; luego da un golpe seco a la mesa.

## Debe verse
- Cuatro curvas alrededor de 1 g: la bruta, con ruido, y las tres filtradas, más limpias.
- Tras el golpe, la media móvil reacciona con unos 7,5 ms de retraso, el FIR con unos 20 ms y el Butterworth hacia los 15 ms. Pendiente de medir en placa.
