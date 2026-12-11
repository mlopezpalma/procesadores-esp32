# Prueba en placa — 36b-tdisplay-s3-i80

## Material
- LilyGO T-Display S3 **Touch** (con el CST816). Cable USB-C.

## Conexiones
| Señal | GPIO (variante `lilygo_t_display_s3`) |
|---|---|
| D0–D7 del ST7789 | 39, 40, 41, 42, 45, 46, 47, 48 |
| WR / RD / DC / CS / RES | 8 / 9 / 7 / 6 / 5 |
| Retroiluminación / POWER_ON | 38 / 15 |
| Táctil SDA / SCL / INT / RST | 18 / 17 / 16 / 21 |

Todo está en la placa: no hay que cablear nada.

## Pasos
1. Sube el programa y abre el monitor serie a 115 200 baudios (USB-CDC del S3).
2. Mira la primera línea: fotogramas por segundo del relleno completo.
3. Haz un toque, una pulsación larga y deslizamientos en las cuatro direcciones.

## Debe verse
- `i80 8 bits a 15000000 Hz: … fotogramas/s`, por debajo del ideal de ≈ 138 fps del libro (valor: pendiente de medir en placa).
- Si la imagen sale desplazada unos píxeles, ajusta `offset_x` (35) en `pantalla.h`.
- Los gestos aparecen en el monitor y en la pantalla.
