# Prueba en placa — 37d-osciloscopio

## Material
- CYD o ESP32-S3 con módulo ILI9341 + XPT2046 (como 37a).
- Resistencia de 10 kΩ y condensador de 100 nF; cables.

## Conexiones
| Señal | CYD (conector P3/CN1) | S3 |
|---|---|---|
| PWM de prueba (1 kHz) | GPIO27 | GPIO2 |
| Entrada del ADC | GPIO35 | GPIO1 |
| RC: 10 kΩ del PWM a la entrada; 100 nF de la entrada a GND | — | — |

**No metas más de 3,3 V en la entrada del ADC.**

## Pasos
1. Monta el RC y sube el programa.
2. Mueve el deslizador del disparo y cambia la base de tiempo (x1, x2, x5, x10).
3. Quita el condensador: debe verse la onda cuadrada.

## Debe verse
- Con el RC, una onda triangular redondeada entre ≈ 1,25 y ≈ 2,05 V (≈ 1550 y 2540 cuentas), quieta en pantalla y `≈ 1000 Hz`.
- Con x10 la traza parece casi plana: es aliasing (lo explica el capítulo).
- Con el nivel fuera de la señal, «(sin disparo)» y la traza corre.
