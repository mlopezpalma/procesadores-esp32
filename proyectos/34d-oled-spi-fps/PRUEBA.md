# Prueba en placa — 34d-oled-spi-fps

## Material
- Una placa de cualquier variante.
- Una OLED de 128 x 64 con interfaz SPI de 7 pines (GND, VCC, D0, D1, RES, DC, CS) con SSD1306 o SH1106.

## Conexiones
| OLED | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| D0 (SCK) | 18 | 36 | 12 | 6 | 6 | 4 |
| D1 (MOSI) | 23 | 35 | 11 | 7 | 7 | 5 |
| CS | 4 | 34 | 10 | 10 | 18 | 1 |
| DC | 27 | 33 | 14 | 4 | 19 | 2 |
| RES | 33 | 18 | 21 | 3 | 20 | 3 |

## Pasos
1. Pon `OLED_SH1106` según tu módulo, carga el programa y abre el monitor serie.
2. Apunta las imágenes por segundo de cada frecuencia.

## Debe verse
- La pantalla muestra `SPI 1 MHz`, `SPI 4 MHz`… y un cuadrado que se mueve deprisa.
- Cada 2 s, una línea por frecuencia: ` 8 MHz:   … us por imagen, … imagenes/s`: (pendiente de medir en placa).
- El tiempo no baja en proporción a la frecuencia: a 8 y 10 MHz el bus solo tarda ≈ 1 ms y lo que manda es el dibujo en la CPU.
