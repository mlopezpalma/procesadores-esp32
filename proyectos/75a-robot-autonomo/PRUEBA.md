# Prueba en placa — 75a-robot-autonomo

## Material
- XIAO ESP32S3 Sense con su cámara OV2640, mirando al suelo unos 15 cm por delante del eje.
- Chasis del 29a: dos motorreductores con encoder, TB6612FNG, batería de 3 celdas con fusible de 2 A, regulador de 5 V y condensador de 470 µF en VM.
- MPU-6050, VL53L0X e INA219 (shunt de 0,1 Ω) en el mismo bus I2C; radar HLK-LD2450 a 5 V.
- Circuito de cinta aislante negra sobre suelo claro, una caja como obstáculo y un móvil o PC con Chrome o Edge.
- Opcional: broker Mosquitto en la red y `include/secretos.h` con la WiFi.

## Conexiones
| Señal | XIAO ESP32S3 Sense |
|---|---|
| TB6612 AIN1 / AIN2 (motor izquierdo) | GPIO1 (D0) / GPIO2 (D1) |
| TB6612 BIN1 / BIN2 (motor derecho) | GPIO3 (D2) / GPIO4 (D3) |
| SDA / SCL (MPU-6050, VL53L0X, INA219) | GPIO5 (D4) / GPIO6 (D5) |
| Encoder izquierdo A / B | GPIO7 (D8) / GPIO8 (D9) |
| Encoder derecho A / B | GPIO9 (D10) / GPIO43 (D6) |
| TX del LD2450 | GPIO44 (D7) |
| STBY, PWMA, PWMB del TB6612 | 3V3 |
| GND | común: placa, puente, sensores, regulador y batería |

## Pasos
1. Con el robot en alto, enciende y mira el monitor serie: `# 75a en marcha` y, cada 5 s, el estado y los peores tiempos de cada tarea.
2. Abre `web/robot/index.html` (servida por `localhost` o https), pulsa «Conectar» y elige `Robot-75a`.
3. Pulsa «Manual» y mueve el joystick: las ruedas giran en el sentido pedido. Suelta y desconecta: se paran en menos de 0,5 s.
4. Pon el robot en el circuito y pulsa «Automático»: sigue la cinta.
5. Pon la caja en la cinta: debe frenar y quedarse parado a unos 15 cm. Quítala: sigue al cabo de 1 s.
6. Cruza delante del robot a menos de 1 m: se para mientras sigas en su pasillo y 2 s más.
7. Levanta el robot e inclínalo más de 30°: pasa a «fallo» (motivo 1) y no se mueve hasta «Rearmar».
8. Con la WiFi configurada: `mosquitto_sub -t 'robot/+/#' -v` muestra `disponible online` y la telemetría cada 500 ms; `python -m robot.telemetria_robot --host <broker>` la resume.

## Debe verse
- Estados en el orden esperado en la página y en la telemetría.
- Peores tiempos de cálculo (`us` del JSON): control, visión, comportamiento y sensores (pendiente de medir en placa).
- Corriente de la batería con el robot avanzando a 0,25 m/s, del INA219: (pendiente de medir en placa).
- Distancia real de parada ante la caja: (pendiente de medir en placa).

**Seguridad:** la primera vez, con el robot en alto y fusible de 2 A; si un motor se embala, desconecta la batería, no la placa.
