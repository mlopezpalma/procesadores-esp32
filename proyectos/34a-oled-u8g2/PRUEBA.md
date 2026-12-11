# Prueba en placa — 34a-oled-u8g2

## Material
- Una placa de cualquier variante.
- Una OLED de 128 x 64 por I2C: de 0,96" con SSD1306 o de 1,3" con SH1106.

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |

## Pasos
1. Comprueba con el escáner del capítulo de I2C que la OLED contesta en 0x3C.
2. Carga el programa con `OLED_SH1106` según tu módulo y `BUFER_COMPLETO 1`; anota el tiempo por imagen.
3. Cambia a `BUFER_COMPLETO 0`, vuelve a cargar y anota el tiempo.
4. Con un SH1106, carga una vez con `OLED_SH1106 0` y mira el borde derecho.

## Debe verse
- Primera línea: `Pequeña canción: áéíóú` con todas las tildes y la ñ; debajo, el tiempo de la imagen; una pelota que rebota en un marco.
- El monitor imprime `Búfer de U8g2: 1024 bytes` (o 128 con páginas) y cada 50 imágenes `… us por imagen = … imagenes/s`.
- Tiempos por imagen con búfer completo y por páginas: (pendiente de medir en placa). El cálculo da ≈ 26,6 ms de bus a 400 kHz.
- Un SH1106 con el constructor del SSD1306 muestra la imagen desplazada 2 columnas y una franja de píxeles basura en un borde.
