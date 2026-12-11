# Prueba en placa — 05b-servo

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Servo de modelismo (SG90 o similar) y fuente de 5 V aparte (≥ 1 A).

## Conexiones
| Servo | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| Señal (naranja o amarillo) | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| Alimentación (rojo) | +5 V de la fuente | igual | igual | igual |
| Masa (marrón) | GND de la fuente **y** GND de la placa | igual | igual | igual |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Observa el barrido automático.
3. Escribe `0`, `90` y `180` y pulsa Intro.

## Debe verse
- `90 grados -> 1500 us ->  1228 cuentas` al arrancar.
- El servo barre de 0 a 180 grados en pasos de 10 cada 300 ms.
- Al escribir un ángulo, el barrido se para y el servo va a ese ángulo. Si zumba o tiembla en los extremos, ajusta `ANCHO_MIN_US` y `ANCHO_MAX_US`.
