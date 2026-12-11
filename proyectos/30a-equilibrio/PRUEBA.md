# Prueba en placa — 30a-equilibrio

## Material
- Chasis de robot de equilibrio de dos ruedas con la batería arriba; dos motorreductores con encoder; puente H doble TB6612FNG; batería de 3 celdas con fusible.
- MPU6050 (módulo GY-521) atornillado firme al cuerpo: x hacia delante, z hacia arriba.
- Placa ESP32, S3, C6 o H2; una cuerda floja atada por arriba para las primeras pruebas.

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| Puente izquierdo IN1 / IN2 | GPIO18 / 19 | GPIO4 / 5 | GPIO18 / 19 | GPIO10 / 11 |
| Puente derecho IN1 / IN2 | GPIO25 / 26 | GPIO15 / 16 | GPIO20 / 21 | GPIO12 / 13 |
| Encoder izquierdo A / B | GPIO32 / 33 | GPIO6 / 7 | GPIO6 / 7 | GPIO1 / 0 |
| Encoder derecho A / B | GPIO4 / 23 | GPIO17 / 18 | GPIO2 / 3 | GPIO4 / 5 |
| SDA / SCL del MPU6050 | GPIO21 / 22 | GPIO8 / 9 | GPIO23 / 22 | GPIO2 / 3 |

## Pasos
1. Sin batería de motores, sube el programa y abre el monitor. Inclina el robot a mano hacia delante: la segunda columna (θ en grados) debe ser positiva.
2. Con la batería y el robot sujeto en el aire, inclínalo hacia delante pasando por la vertical: las dos ruedas deben girar hacia delante. Si no, revisa los signos (capítulo, «Montaje»).
3. Con la cuerda floja, ponlo derecho y suéltalo con cuidado. Debe sostenerse.
4. Prueba `kda 2` y `kda 20` y vuelve a `kda 10`. Prueba `v 0.2` y `v 0`, `w 1` y `w 0`.
5. Prueba `lqr 1` y compara.

## Debe verse
- `# lazo de 500 Hz en el núcleo 1` (0 en C6 y H2).
- De pie, θ dentro de ±1°: (pendiente de medir en placa).
- Tiempo de cálculo (última columna) muy por debajo de 2000 µs: (pendiente de medir en placa).
- Al tumbarlo más de 35°, los motores se paran; al ponerlo derecho, vuelve a equilibrar.

**Seguridad:** cuerda o mano cerca en las primeras pruebas; batería con fusible; las ruedas pueden girar a tope si un signo está mal.
