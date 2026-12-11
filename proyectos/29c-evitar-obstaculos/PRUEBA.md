# Prueba en placa — 29c-evitar-obstaculos

## Material
- El chasis de 29b con puente H y batería.
- Un HC-SR04 con divisor en ECHO (1 kΩ arriba, 2 kΩ abajo) y un VL53L0X, los dos mirando hacia delante a la misma altura.
- Cajas de cartón, una pata de silla y un cristal o una botella transparente.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| Motor izquierdo IN1 / IN2 | GPIO18 / 19 | GPIO15 / 16 | GPIO5 / 6 | GPIO18 / 19 | GPIO10 / 11 |
| Motor derecho IN1 / IN2 | GPIO25 / 26 | GPIO17 / 18 | GPIO7 / 10 | GPIO20 / 21 | GPIO12 / 13 |
| SDA / SCL del VL53L0X | GPIO21 / 22 | GPIO8 / 9 | GPIO0 / 1 | GPIO6 / 7 | GPIO2 / 3 |
| TRIG / ECHO (con divisor) del HC-SR04 | GPIO27 / 35 | GPIO4 / 5 | GPIO3 / 4 | GPIO2 / 3 | GPIO4 / 5 |
| VCC | VL53L0X a 3V3; HC-SR04 a 5 V | igual | igual | igual | igual |

## Pasos
1. Con el robot en el aire, acerca la mano: la línea de estado debe mostrar las dos distancias y la velocidad de las ruedas debe bajar.
2. En el suelo, deja que avance hacia una pared y mide con la cinta a qué distancia se para.
3. Pon un cristal delante: compara lo que dice `tof` y lo que dice `us`.
4. Mételo en un rincón y comprueba que alterna el sentido de giro hasta salir.

## Debe verse
- `# VL53L0X listo` al arrancar.
- Distancia a la que se para frente a la pared (objetivo: unos 15 cm): (pendiente de medir en placa).
- Con el cristal, el láser da «nada a la vista» (9) o una distancia mayor y el ultrasonido sí lo ve.

**Seguridad:** velocidad máxima de 0,3 m/s; cuidado con las escaleras: este robot no mira hacia abajo.
