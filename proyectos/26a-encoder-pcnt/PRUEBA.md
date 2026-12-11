# Prueba en placa — 26a-encoder-pcnt

## Material
- Placa ESP32, S3, C6 o H2 (el C3 no tiene PCNT ni MCPWM; el S2 no tiene MCPWM).
- Motorreductor de 12 V con encoder de efecto Hall de dos canales (el libro supone 11 pulsos por vuelta del motor y reductora 30:1; ajusta `PULSOS_MOTOR` y `REDUCTORA` a los tuyos).
- Puente H DRV8833 (motor a 6 V como máximo, VM ≤ 10,8 V) o TB6612FNG (motor a 12 V), y una fuente de laboratorio **separada** para el motor, con límite de corriente a 1 A.
- Condensador electrolítico de 100 µF o más entre VM y GND, junto al puente.

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| IN1 del puente | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| IN2 del puente | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| Canal A del encoder | GPIO32 | GPIO6 | GPIO6 | GPIO1 |
| Canal B del encoder | GPIO33 | GPIO7 | GPIO7 | GPIO0 |
| VCC del encoder | 3V3 | 3V3 | 3V3 | 3V3 |
| GND de la placa, del encoder, del puente y de la fuente del motor | GND común | GND común | GND común | GND común |

## Pasos
1. Con la fuente del motor **apagada**, sube el programa y abre el monitor serie a 115 200 baudios.
2. Gira el eje de salida a mano una vuelta hacia delante: la cuenta debe subir unas 1320 (y `vueltas` ≈ 1,000). Vuelve atrás: debe bajar lo mismo.
3. Enciende la fuente del motor. Escribe `30`, luego `60` y luego `-60`. Anota `w_dif` y `w_per`.
4. Escribe `0` antes de desconectar nada.

## Debe verse
- `1320 cuentas por vuelta de salida` al arrancar.
- Con el eje a mano, la cuenta cambia de 1 en 1 sin saltos y vuelve al mismo valor al volver a la posición inicial.
- Con el motor girando, `w_dif` y `w_per` coinciden en el valor medio; `w_dif` salta en pasos de ≈ 0,48 rad/s y `w_per` es más fino. Valores exactos: (pendiente de medir en placa).
- Si la cuenta sube al girar en un sentido y también en el otro, A y B están mal: revisa que no estén unidos o que llegue el canal B.

**Seguridad:** el eje gira con par suficiente para pellizcar; no lo frenes con los dedos. Con el eje bloqueado, la corriente es la de arranque (capítulo 25): limita la fuente.
