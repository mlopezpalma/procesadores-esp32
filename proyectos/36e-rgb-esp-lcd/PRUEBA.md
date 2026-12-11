# Prueba en placa — 36e-rgb-esp-lcd

## Material
- Waveshare ESP32-S3-Touch-LCD-4.3 (800 × 480, GT911). Cable USB-C. Fuente de 5 V que dé al menos 1 A (la retroiluminación consume).

## Conexiones
| Señal | GPIO |
|---|---|
| PCLK / DE / VSYNC / HSYNC | 7 / 5 / 3 / 46 |
| B3–B7 | 14, 38, 18, 17, 10 |
| G2–G7 | 39, 0, 45, 48, 47, 21 |
| R3–R7 | 1, 2, 42, 41, 40 |
| I2C (GT911 y CH422G) SDA / SCL, INT del táctil | 8 / 9, 4 |

## Pasos
1. Comprueba en la placa el tamaño de la flash; el `platformio.ini` declara 8 MB (si tiene 16 MB, también vale).
2. Sube el programa y abre el monitor.
3. Toca la pantalla con uno y con varios dedos.

## Debe verse
- Ocho barras verticales de colores.
- `Copiar una pantalla: … µs` y, cada segundo, `refresco: … fotogramas/s` cerca de los ≈ 39 fps calculados (pendiente de medir en placa).
- Cuadraditos blancos bajo cada dedo.
- Si la imagen tiembla o se desplaza al escribir en flash: es lo que avisa `bibliotecas.json` (CONFIG_LCD_RGB_ISR_IRAM_SAFE desactivado en el núcleo 3.3.13).
