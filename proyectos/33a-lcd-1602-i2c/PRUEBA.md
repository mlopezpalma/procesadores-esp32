# Prueba en placa — 33a-lcd-1602-i2c

## Material
- Una placa de cualquier variante.
- Un LCD 1602 con adaptador I2C PCF8574 (dirección 0x27, o 0x3F con PCF8574A).
- Si el módulo es de 5 V: un traductor de nivel bidireccional de 2 canales (BSS138) o una versión de 3,3 V del LCD.

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VCC | 5 V (LCD) / 3V3 (traductor) | 5 V (LCD) / 3V3 (traductor) | 5 V (LCD) / 3V3 (traductor) | 5 V (LCD) / 3V3 (traductor) |
| GND | GND | GND | GND | GND |
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |

Con un LCD de 3,3 V, VCC a 3V3 y sin traductor.

## Pasos
1. `pio run -e <entorno> -t upload` y `pio device monitor`.
2. Gira el potenciómetro azul del adaptador (contraste) hasta que se lean los caracteres.
3. Desconecta el puente de la retroiluminación del adaptador y vuelve a ponerlo.

## Debe verse
- Primera línea: `Año 2026 señal`, con la ñ dibujada (sin tildes en las vocales).
- Segunda línea: el termómetro, la temperatura simulada entre 15 y 25 °C con el símbolo de grado y de 0 a 8 barras.
- En el monitor serie, una vez por segundo: `T = 21.3, línea escrita en … us`. Anota ese tiempo: (pendiente de medir en placa). El cálculo del capítulo predice unos 22 ms a 100 kHz.
- Si sale `No hay LCD en 0x27`, prueba con 0x3F o con el escáner del capítulo de I2C.
