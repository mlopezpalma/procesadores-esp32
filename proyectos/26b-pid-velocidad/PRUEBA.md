# Prueba en placa — 26b-pid-velocidad

## Material
- El montaje de 26a (placa, motorreductor con encoder, puente H, fuente separada con límite de corriente y condensador en VM).
- Un PC con Python 3, pyserial y matplotlib para `repo/python/control/telemetria.py`.

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| IN1 del puente | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| IN2 del puente | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| Canal A del encoder | GPIO32 | GPIO6 | GPIO6 | GPIO1 |
| Canal B del encoder | GPIO33 | GPIO7 | GPIO7 | GPIO0 |
| GND | común con el puente, el encoder y la fuente del motor | común | común | común |

## Pasos
1. Comprueba antes con 26a que la cuenta **sube** cuando el ciclo es positivo. Si baja, intercambia A y B (o IN1 e IN2): con el signo al revés, el lazo se realimenta en positivo y el motor se embala.
2. Sube el programa. El monitor va a 921 600 baudios.
3. Escribe `r 5`: el motor debe ir a 5 rad/s y quedarse ahí.
4. Cierra el monitor y, desde `repo/python`, ejecuta `python -m control.telemetria --puerto <tu puerto> --escalon 10`.
5. Repite con `kp 1.26` y `ki 73` (Ziegler-Nichols) escritos antes en el monitor, y compara las figuras.
6. Con `r 10`, frena el eje con un trapo grueso unos segundos y suelta, primero con `aw 1` y luego con `aw 0`.

## Debe verse
- `Lazo en el núcleo 1, comunicaciones en el 0` (en C6 y H2: núcleo 0 los dos).
- El escalón de 10 rad/s sin sobreoscilación apreciable con la sintonía del libro y `calculo_us` muy por debajo de 1000 µs. Valores medidos: (pendiente de medir en placa).
- Con Ziegler-Nichols, sobreoscilación clara.
- Con `aw 0`, al soltar el eje el motor se embala durante un rato; con `aw 1`, mucho menos.

**Seguridad:** fuente del motor separada y con límite de corriente; masa común. No frenes el eje con la mano desnuda. Si el motor se embala, desconecta la fuente del motor, no la placa.
