# Prueba en placa — 22e-ld2450-uart

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un radar HLK-LD2450 y una fuente de 5 V que dé más de 200 mA.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| TX del radar → RX del ESP32 | GPIO26 | GPIO18 / GPIO4 | GPIO4 / GPIO6 | GPIO10 |
| RX del radar ← TX del ESP32 | GPIO27 | GPIO17 / GPIO5 | GPIO5 / GPIO7 | GPIO11 |
| VCC (5 V) | 5V (VIN) | 5V | 5V | 5V |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa con el radar en vertical, mirando a la habitación.
2. Camina de izquierda a derecha a 2 m y luego acércate de frente.
3. Pide a otra persona que entre: deben aparecer dos blancos.

## Debe verse
- Cinco líneas por segundo, una por blanco, con x, y, distancia, ángulo y velocidad; `nadie` si no hay nadie.
- x cambia de signo al cruzar el eje del radar. El signo de v al acercarte o alejarte: (pendiente de medir en placa; la hoja de datos solo define el bit de signo).
