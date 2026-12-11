# Prueba en placa — 35b-tft-dma-sprites

## Material
- Una placa de cualquier variante y el mismo TFT de 35a.

## Conexiones
| Pantalla | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| SCK (SCL) | 18 | 36 | 12 | 6 | 6 | 4 |
| MOSI (SDA) | 23 | 35 | 11 | 7 | 7 | 5 |
| MISO (SD) | 19 | 37 | 13 | 5 | 2 | 0 |
| CS | 4 | 34 | 10 | 10 | 18 | 1 |
| D/C | 27 | 33 | 14 | 4 | 19 | 2 |
| RST | 33 | 18 | 21 | 3 | 20 | 3 |
| BL (LED) | 32 | 21 | 47 | 1 | 21 | 10 |

## Pasos
1. Carga el programa y abre el monitor serie.
2. Deja que pase por los dos modos dos veces.

## Debe verse
- Seis pelotas de colores rebotan sobre un fondo degradado, sin parpadeo ni franjas.
- Cada 5 s: `Modo sin DMA: … imagenes/s` y `Modo con DMA y doble búfer: … imagenes/s`: (pendiente de medir en placa). El modelo del capítulo predice ≈ 21 y ≈ 31 imágenes/s con 2 ms de dibujo por franja.
- `Cada sprite: 19200 B; libre: … B`.
