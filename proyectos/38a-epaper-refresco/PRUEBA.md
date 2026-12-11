# Prueba en placa — 38a-epaper-refresco

## Material
- Módulo de tinta electrónica de 2,9" con el panel GDEY029T94 (SSD1680), 296 × 128, por SPI de 4 hilos (con BUSY y RST).
- Cualquier placa del libro.

## Conexiones
| Señal del módulo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| SCK (CLK) | 18 | 12 | 4 | 6 | 4 |
| MOSI (DIN) | 23 | 11 | 6 | 7 | 5 |
| CS | 5 | 10 | 7 | 18 | 1 |
| DC | 17 | 9 | 5 | 19 | 0 |
| RST | 16 | 8 | 10 | 20 | 10 |
| BUSY | 4 | 7 | 3 | 21 | 11 |
| VCC / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND |

## Pasos
1. Sube el programa y abre el monitor.
2. Mira el panel mientras hace el primer refresco y los parciales.
3. Desconecta la placa al final: la imagen se queda.

## Debe verse
- `completo: … ms` (el panel parpadea varias veces) y doce líneas `parcial`/`completo` con su tiempo (pendiente de medir en placa; la hoja de datos da 3 s y 0,3 s, y GxEPD2 espera 1750 y 400 ms).
- El número cambia sin parpadeo en los parciales; tras varios, puede quedar una sombra del número anterior que el completo borra.
