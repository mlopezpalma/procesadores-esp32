# Prueba en placa — 34b-oled-adafruit-gfx

## Material
- Una placa de cualquier variante.
- Una OLED de 128 x 64 con SSD1306 por I2C (0x3C).

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |

## Pasos
1. Carga el programa y abre el monitor serie.
2. Compara el tiempo de `display()` con el de 34a con búfer completo.

## Debe verse
- `begin() ha reservado 1024 bytes` o algo más (el montón añade su cabecera): (pendiente de medir en placa).
- En pantalla: `Año: 2026  Señal`, `Temperatura 21,5°C` con la ñ y el símbolo de grado, el tiempo en letra doble y una línea que crece abajo.
- Cada 50 imágenes: `display(): … us`. El cálculo del capítulo da ≈ 23,5 ms a 400 kHz: (pendiente de medir en placa).
