# Prueba en placa — 27e-servos-serie-sts

> **Seguridad.** Mira en la hoja de datos de tu servo la tensión de alimentación y no la superes. Los servos STS tienen mucho par: ningún dedo cerca de los brazos al mover. Si `carga` o la temperatura suben sin moverse, quita la alimentación.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Uno o varios servos Feetech STS (STS3215 o similar) con ID distintos, su fuente, un 74HC126 y un 74HC125 alimentados a 3,3 V (o una placa adaptadora de bus para estos servos).

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| RX ← salida del 74HC125 | GPIO18 | GPIO17 | GPIO6 | GPIO10 | GPIO4 |
| TX → entrada del 74HC126 | GPIO19 | GPIO18 | GPIO7 | GPIO11 | GPIO5 |
| RTS → OE (126) y /OE (125) | GPIO23 | GPIO16 | GPIO3 | GPIO21 | GPIO13 |
| Bus de datos | salida del 126 y entrada del 125, unidas al hilo de datos del servo | igual | igual | igual | igual |
| GND | GND de la fuente de los servos y de la placa | igual | igual | igual | igual |

## Pasos
1. Conecta un solo servo primero. Sube el programa.
2. Escribe `p 1 1024`, `p 1 3072`, `p 1 2048` (cambia el 1 por el ID de tu servo).
3. Sujeta el brazo con la mano (suave) y mira cómo cambia `carga`.

## Debe verse
- `1 servos en el bus` y una línea por segundo: `ID 1 pos=… (…°) v=… carga=…% … V … °C I=… [… us]`.
- El tiempo de la lectura, por encima del mínimo calculado de 290 µs (pendiente de medir en placa).
- Si sale `0 servos en el bus`, revisa la velocidad (1 Mbaudio) y el sentido de OE y /OE.
