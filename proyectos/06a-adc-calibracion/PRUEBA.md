# Prueba en placa — 06a-adc-calibracion

## Material
- Placa ESP32 o S2 (barrido con el DAC) o S3, C3, C6, H2 (potenciómetro).
- Potenciómetro de 10 kΩ y polímetro.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| PIN_ADC | GPIO34 | GPIO1 | GPIO1 | GPIO3 | GPIO2 | GPIO2 |
| PIN_DAC (cable a PIN_ADC) | GPIO25 | GPIO17 | — | — | — | — |
| Cursor del potenciómetro | PIN_ADC | PIN_ADC | PIN_ADC | PIN_ADC | PIN_ADC | PIN_ADC |
| Extremos del potenciómetro | 3,3 V y GND | igual | igual | igual | igual | igual |

## Pasos
1. ESP32/S2: une PIN_DAC con PIN_ADC, sube el programa y copia la tabla CSV del barrido.
2. Después (o en las demás variantes) quita el cable del DAC, pon el potenciómetro y lee varios puntos con el polímetro al lado.
3. Guarda la tabla en `adc.csv` para dibujar las curvas.

## Debe verse
- Cabecera `codigo_dac,bruto,mv_ingenuo,mv_calibrado` y 52 líneas de barrido en ESP32/S2.
- `mv_calibrado` se parece más a la lectura del polímetro que `mv_ingenuo`. Diferencias concretas: pendientes de medir en placa.
- Cerca de 0 V el código bruto se queda en 0 durante varios pasos (zona muerta).
