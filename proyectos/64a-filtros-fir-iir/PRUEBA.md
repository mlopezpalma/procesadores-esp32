# PRUEBA — 64a-filtros-fir-iir

## Material
- Una placa de cualquier variante (ESP32, S2, S3, C3, C6 o H2) y su cable USB.

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| (ninguno) | — | — | — | — | — | — |

## Pasos
1. `pio run -e esp32s3 -t upload` (o el entorno de tu placa) y `pio device monitor`.
2. Escribe `i` y copia la tabla de la respuesta al impulso.
3. Escribe `e` (escalón) y `b` (barrido).
4. Compara con `figuras/png/64-impulso-escalon.png` y con la respuesta de SciPy.

## Debe verse
- `64a: FIR de 47 coef. y Butterworth de 2 secciones, fs = 16000 Hz`.
- Impulso: el FIR, con su máximo en n = 23 (≈ 0,43 × 0,5) y simétrico; el Butterworth, con su máximo hacia n = 2.
- Escalón: las dos columnas llegan a 0,5; las Q15 difieren de las float en unas pocas cienmilésimas.
- Barrido: unos 0 dB hasta 3000 Hz en las cuatro columnas; −60 dB o menos desde 4000 Hz en las del FIR (pendiente de medir en placa).
