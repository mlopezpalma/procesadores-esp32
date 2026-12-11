# Prueba en placa — 22a-ultrasonidos-temperatura

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un HC-SR04 y dos resistencias (1 kΩ y 2 kΩ) para el divisor de ECHO; o un HC-SR04P, que funciona a 3,3 V.
- Una cinta métrica, una pared o una caja plana, y un termómetro de ambiente.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 / C3 / H2 | C6 |
|---|---|---|---|
| VCC | 5V (VIN) | 5V | 5V |
| TRIG | GPIO25 | GPIO4 | GPIO2 |
| ECHO (por el divisor 1 kΩ / 2 kΩ) | GPIO26 | GPIO5 | GPIO3 |
| GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Mide con la cinta la distancia a la pared (por ejemplo, 1,00 m) y compárala.
3. Envía `t` seguido de la temperatura del termómetro, por ejemplo `t 24.5`.

## Debe verse
- Una línea por medida con el tiempo de vuelo, la distancia corregida y la que daría 343 m/s.
- Con la pared a 1 m: vuelo de unos 5,8 ms a 20 °C. Distancias medidas: (pendiente de medir en placa).
- `sin eco` si no hay nada delante o ECHO no llega al pin.
