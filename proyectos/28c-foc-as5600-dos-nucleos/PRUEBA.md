# Prueba en placa — 28c-foc-as5600-dos-nucleos

> **Seguridad.** El motor se mueve solo al arrancar (`initFOC`): déjalo libre. `V_LIMITE` = 3 V para un motor de ≈ 10 Ω por fase; si el tuyo tiene menos resistencia, bájalo en proporción. Fuente de 12 V con límite de corriente. Si el motor se calienta parado, corta.

## Material
- Placa ESP32, S3 (dos núcleos), o S2, C3, C6 (un núcleo). No H2 (ver capítulo).
- Motor de cardán de 7 pares de polos (o cambia `PARES_POLOS`), puente SimpleFOC Mini o DRV8313, módulo AS5600 con imán diametral centrado en el eje, fuente de 12 V.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 |
|---|---|---|---|---|
| IN1, IN2, IN3 del puente | GPIO25, 26, 27 | GPIO4, 5, 6 | GPIO3, 4, 5 | GPIO18, 19, 20 |
| EN del puente | GPIO14 | GPIO7 | GPIO10 | GPIO21 |
| SDA / SCL del AS5600 | GPIO21 / 22 | GPIO8 / 9 | GPIO6 / 7 | GPIO6 / 7 |
| GND | común a fuente, puente, AS5600 y placa | igual | igual | igual |

## Pasos
1. Prueba antes el sensor con 28d.
2. Sube 28c: el motor se mueve un poco y SimpleFOC imprime el resultado de la alineación.
3. `m 0`, `t 1` (par), `t -1`, `t 0`.
4. `m 1`, `t 5` (velocidad), `t -5`.
5. `m 2`, `t 3.14` (posición) y empuja el eje con el dedo.

## Debe verse
- Cada segundo `lazo … Hz | núcleo 0 | …`; anota la frecuencia del lazo en tu variante (pendiente de medir en placa).
- En modo posición, el motor vuelve a 3,14 rad al soltarlo y no vibra.
