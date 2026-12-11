# Prueba en placa — 29b-seguidor-de-linea

## Material
- El chasis de 29a (sin necesidad de encoders) con un puente H doble y batería.
- Regleta de 5 sensores TCRT5000 (o QTR analógica) a 3–6 mm del suelo y 6 cm por delante del eje; 4 sensores en el C3.
- Una pista de cinta aislante negra de 19 mm sobre suelo claro, con rectas y curvas de al menos 0,5 m de radio.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| Sensores, de derecha a izquierda | GPIO36, 39, 34, 35, 32 | GPIO1–5 | GPIO1, 2, 4, 5, 6 | GPIO0, 1, 3, 4 | GPIO0, 1, 2, 3, 6 | GPIO1–5 |
| Motor izquierdo IN1 / IN2 | GPIO18 / 19 | GPIO10 / 11 | GPIO15 / 16 | GPIO5 / 6 | GPIO18 / 19 | GPIO10 / 11 |
| Motor derecho IN1 / IN2 | GPIO25 / 26 | GPIO12 / 13 | GPIO17 / 18 | GPIO7 / 10 | GPIO20 / 21 | GPIO12 / 13 |
| Alimentación de la regleta | 3V3 y GND | igual | igual | igual | igual | igual |

## Pasos
1. Al arrancar, durante 4 s, pasa la regleta varias veces sobre la cinta a mano.
2. Comprueba en el monitor que cada sensor tiene un blanco y un negro bien separados.
3. Pon el robot sobre la línea y escribe `g`. Con `v 0.3` y `kp 333` debe seguir la pista.
4. Prueba `kp 83` (oscila) y `kp 1300`; luego `v 0.5` sin cambiar kp.
5. En una curva cerrada, añade `ki 666` y compara el error que imprime en la curva.

## Debe verse
- Líneas `posición_mm,giro` a 20 Hz; en las rectas, la posición oscila poco alrededor de 0.
- Con kp/4, oscilación visible; a 0,5 m/s con el mismo kp, más culebreo que a 0,3 m/s.
- Error medio en la curva con P y con PI: (pendiente de medir en placa).

**Seguridad:** la primera vez, con el robot sujeto o a poca velocidad (`v 0.15`); `g` otra vez lo para.
