# Prueba en placa — 67e-seguidor-linea

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Chasis de dos ruedas, DRV8833, dos motores de 3–6 V, 4 pilas AA, regulador de 5 V, dos resistencias de 10 kΩ.
- Cinta aislante negra sobre suelo claro.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense |
|---|---|---|
| AIN1 / AIN2 (motor izquierdo) | GPIO13 / GPIO15 | GPIO1 / GPIO2 |
| BIN1 / BIN2 (motor derecho) | GPIO14 / GPIO2 | GPIO4 / GPIO5 |
| 10 kΩ a GND | en GPIO15 y GPIO2 | no hace falta |
| SLP del DRV8833 | 3V3 | 3V3 |
| VM | pilas (6 V) | pilas |

La cámara mira al suelo, inclinada, unos 15 cm por delante del eje.

## Pasos
1. Sube el programa con el robot en alto (ruedas sin tocar el suelo) y la SD fuera.
2. Pon una tira negra delante de la cámara y muévela a izquierda y derecha.
3. Pon el robot sobre el circuito.

## Debe verse
- `t=… e=… giro=… | visión … us`; con la línea a la derecha, `e > 0` y acelera la rueda izquierda.
- Sin línea, los motores se paran. En el circuito, sigue la cinta; ajusta `KP`, `KD` y `BASE`.
