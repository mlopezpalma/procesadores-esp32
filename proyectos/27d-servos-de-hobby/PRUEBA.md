# Prueba en placa — 27d-servos-de-hobby

> **Seguridad.** Los servos se alimentan de una fuente de 5 V aparte (≥ 2 A), nunca del pin de 5 V de la placa. Masas unidas. Sin nada montado en el brazo del servo en la primera prueba.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Dos servos SG90 o parecidos y una fuente de 5 V.

## Conexiones
| Servo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| Servo 0, señal | GPIO25 | GPIO4 | GPIO4 | GPIO18 | GPIO10 |
| Servo 1, señal | GPIO26 | GPIO5 | GPIO5 | GPIO19 | GPIO11 |
| Rojo | +5 V de la fuente | igual | igual | igual | igual |
| Marrón | GND de la fuente y de la placa | igual | igual | igual | igual |

## Pasos
1. Sube el programa: los dos servos van a 90°.
2. `0 0`, `0 180`, `w 30`, `0 0`, `1 45`.

## Debe verse
- `objetivo 0, 90 a 120 grados/s -> 500 us` y el servo 0 yendo a 0° en ≈ 0,75 s.
- Con `w 30`, el mismo recorrido tarda unos 6 s.
- Si zumba en un extremo, reduce el rango en `ANCHO_MIN_US`/`ANCHO_MAX_US`.
