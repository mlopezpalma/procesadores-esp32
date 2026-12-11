# Prueba en placa — 35a-tft-lovyangfx

## Material
- Una placa de cualquier variante.
- Un módulo TFT SPI de 240 x 320 con ST7789 (2,0") o ILI9341 (2,4" o 2,8").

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
1. Pon `PANEL_ILI9341` según tu módulo en `include/pantalla.h`.
2. Carga el programa y abre el monitor serie.
3. Si la imagen sale en negativo, cambia `invert`; si rojo y azul se cambian, `rgb_order`.
4. Si ves píxeles sueltos, baja `F_SPI` a 26,67, 20 o 10 MHz.

## Debe verse
- Cuatro barras de degradado: rojo, verde, azul y gris, de negro a pleno; en el verde hay el doble de escalones (64) que en el rojo y el azul (32), aunque cuesta verlo.
- Debajo, `RGB565  … us` con el tiempo de `fillScreen` y el nombre del controlador.
- El monitor: `fillScreen: … us (… imagenes/s)`: (pendiente de medir en placa). El cálculo da ≈ 30,7 ms a 40 MHz.
- La retroiluminación baja y sube en 4 s, con un cambio de brillo que parece uniforme gracias a la gamma.
