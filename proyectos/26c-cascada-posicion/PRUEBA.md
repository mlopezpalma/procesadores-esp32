# Prueba en placa — 26c-cascada-posicion

## Material
- El montaje de 26a y 26b.
- Módulo INA219 con resistencia de derivación de 0,1 Ω en serie con el positivo de la fuente del motor (entre la fuente y VM del puente).

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| IN1 / IN2 del puente | GPIO18 / GPIO19 | GPIO4 / GPIO5 | GPIO18 / GPIO19 | GPIO10 / GPIO11 |
| A / B del encoder | GPIO32 / GPIO33 | GPIO6 / GPIO7 | GPIO6 / GPIO7 | GPIO1 / GPIO0 |
| SDA del INA219 | GPIO21 | GPIO8 | GPIO23 | GPIO12 |
| SCL del INA219 | GPIO22 | GPIO9 | GPIO22 | GPIO22 |
| VCC del INA219 | 3V3 | 3V3 | 3V3 | 3V3 |
| VIN+ / VIN− del INA219 | fuente del motor (+) / VM del puente | igual | igual | igual |
| GND | común | común | común | común |

## Pasos
1. Mide la R y la k de tu motor (capítulo 25) y cámbialas en `R_MOTOR` y `K_MOTOR`.
2. Sube el programa y abre el monitor a 921 600 baudios. No debe aparecer `# INA219 no responde`.
3. Escribe `p 90`: el eje de salida gira un cuarto de vuelta y se para.
4. Escribe `e 180` y guarda las 1500 líneas del registro; dibújalas con un script como `repo/python/control/telemetria.py`, cambiando las columnas.
5. Con `p 0`, sujeta el eje con un trapo y pide `p 360`: la corriente medida no debe pasar mucho de 2 A.

## Debe verse
- La posición llega al valor pedido sin pasarse de forma apreciable y la velocidad no supera ≈ 15 rad/s.
- En el registro, `i` se queda cerca de 2 A o por debajo mientras el motor acelera. Valores medidos: (pendiente de medir en placa).
- Si la corriente pasa de 3 A, aparece `# DISPARO` y el motor queda en rueda libre hasta escribir `x 0`.

**Seguridad:** el límite de corriente del programa usa un modelo; la protección de verdad es la fuente con límite de corriente y un fusible en serie con el motor. Masa común; fuente del motor separada.
