# PRUEBA — 14d-tdm-cuatro-ranuras

## Material
- Una placa S3, C3, C6 o H2 (el ESP32 y el S2 no tienen TDM) y un analizador lógico.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| BCLK → D0 | 5 | 4 | 18 | 10 |
| WS → D1 | 6 | 5 | 19 | 11 |
| DOUT → D2 | 7 | 6 | 20 | 12 |
| GND | GND | GND | GND | GND |

## Pasos
1. `pio run -e esp32s3 -t upload` y `pio device monitor`.
2. Captura 50 ms a 16 MHz y expórtalos en CSV desde PulseView.
3. `python -m decodificadores i2s tdm.csv --formato pcm --bits 16 --ranuras 4 --canal D0=BCLK --canal D1=WS --canal D2=SD`.

## Debe verse
- `TDM: 4 ranuras, BCLK = 1024000 Hz en GPIO…`.
- En el analizador, un pulso de WS de un BCLK cada 62,5 µs y cuatro palabras detrás.
- El decodificador imprime muestras 0x10nn, 0x20nn, 0x40nn y 0x80nn (esta, negativa) en las ranuras 0 a 3, sin errores.
