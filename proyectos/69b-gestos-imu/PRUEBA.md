# Prueba en placa — 69b-gestos-imu

## Material
- El mismo montaje que en 69a: placa y MPU6050 sujetos a la muñeca.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND y AD0 | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie a 115 200 baudios.
2. Anota la autoprueba.
3. Con la mano quieta 10 s, después haz diez veces cada gesto con 2 s de pausa entre uno y otro.

## Debe verse
- Autoprueba: `red_int8: 6 iguales`; en TFLite Micro, iguales o a ±1.
- Ninguna línea `GESTO` con la mano quieta.
- Una línea `GESTO: clase (p %), … µs, núcleo 0` por gesto (núcleo 0 en ESP32 y S3).
- Aciertos por gesto con tus movimientos: (pendiente de medir en placa). Serán menos que con los datos sintéticos.
