# Prueba en placa — 21c-podometro

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2 alimentada por batería o con un cable USB largo.
- Un módulo LIS3DH con SDO a GND (dirección 0x18).

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Camina 20 pasos contándolos, con la placa en la mano y después en el bolsillo.
3. Sacude la placa con la mano sin caminar.

## Debe verse
- Una línea por paso con el número, la cadencia en pasos por minuto y la distancia con una zancada supuesta de 0,7 m.
- Pasos contados frente a pasos reales en la mano y en el bolsillo: (pendiente de medir en placa).
- Al sacudir deprisa, el programa no cuenta más de 4 pasos por segundo.
