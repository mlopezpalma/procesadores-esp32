# Prueba en placa — 27c-rampas-fastaccelstepper

> **Seguridad.** La misma que en 27a: Vref ajustado, condensador junto a VMOT y motor conectado antes de alimentar.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2 (en H2, compruébalo: la tabla de FastAccelStepper no lo cita).
- Módulo A4988, DRV8825 o TMC2209 en modo STEP/DIR, motor NEMA 17, fuente de 12–24 V.

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| STEP | GPIO25 | GPIO4 | GPIO4 | GPIO18 | GPIO10 |
| DIR | GPIO26 | GPIO5 | GPIO5 | GPIO19 | GPIO11 |
| EN | GPIO27 | GPIO6 | GPIO10 | GPIO20 | GPIO12 |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Escribe `t`, después `s 400` y después `j 2000`.
3. Copia cada tabla CSV y dibújala en el PC (posición y velocidad frente a tiempo).

## Debe verse
- `t`: rampa trapezoidal y `fin: 1500 ms` aproximadamente (calculado: 1,50 s).
- `s 400`: la velocidad arranca curvada; dura algo más.
- `j 2000`: arranca a saltos; si el motor pierde pasos, el carro no vuelve al mismo sitio.
