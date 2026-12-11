# PRUEBA — 64b-esp-dsp-ciclos

## Material
- Una placa de cada variante que tengas (ESP32, S3, C3, C6, H2); el interés está en comparar.

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| (ninguno) | — | — | — | — | — | — |

## Pasos
1. Carga el programa en cada placa y abre el monitor serie.
2. Anota las tres líneas: FIR, biquad y FFT.

## Debe verse
- La frecuencia de la CPU (240, 160 o 96 MHz según la variante).
- Ciclos por muestra de la versión propia y de ESP-DSP, y una diferencia máxima entre las dos del orden de 10⁻⁶ (redondeo de float).
- En el ESP32 y el S3, ESP-DSP más rápida que la versión propia en el FIR; en el S3, la mayor ventaja. Valores pendientes de medir en placa; compáralos con la tabla del capítulo.
