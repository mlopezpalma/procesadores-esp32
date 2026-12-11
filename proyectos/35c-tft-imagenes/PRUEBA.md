# Prueba en placa — 35c-tft-imagenes

## Material
- Una placa de cualquier variante y el mismo TFT de 35a.
- Opcional: un módulo de microSD por SPI y una tarjeta FAT32 con `prueba.jpg` e `icono.png` (de `data/`) en la raíz.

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
| CS de la microSD | 26 | 17 | 16 | 0 | 22 | 11 |

La microSD comparte SCK, MOSI y MISO con la pantalla.

## Pasos
1. Sube los archivos: `pio run -e <entorno> -t uploadfs`.
2. Carga el programa y abre el monitor serie.
3. Si tienes microSD, conéctala con los archivos copiados y reinicia.

## Debe verse
- La carta de ajuste en JPEG (cuatro bandas de degradado y el texto `JPEG 240x160`) y encima la cara amarilla del PNG, con su fondo transparente (se ve la carta alrededor del círculo).
- Debajo: `LittleFS`, `JPEG ok … ms` y `PNG ok … ms`: (pendiente de medir en placa).
- Con microSD, cada 4 s alterna con la misma imagen leída de `microSD`. Sin ella: `Sin microSD: solo LittleFS`.
