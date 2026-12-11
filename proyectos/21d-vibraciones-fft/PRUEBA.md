# Prueba en placa — 21d-vibraciones-fft

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo ICM-42688-P en I2C (dirección 0x68, AD0 a GND).
- Una fuente de vibración: un ventilador de PC, un motor pequeño o un móvil vibrando.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| INT1 | GPIO4 | GPIO4 | GPIO4 (C3) / GPIO2 (C6) | GPIO4 |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Apoya el sensor sobre la fuente de vibración, con cinta adhesiva.
3. Envía `a` (200 Hz) y luego `b` (1 kHz) y compara los picos.

## Debe verse
- `Frecuencia de muestreo medida` cerca de 1000 Hz (o de 200 Hz tras `a`): la marca el reloj del sensor.
- Tres picos con su frecuencia y amplitud en mg. Para un ventilador, la frecuencia de giro y sus armónicos.
- Picos que se mueven al cambiar de 1 kHz a 200 Hz: son alias. Valores: (pendiente de medir en placa).
- `Sin interrupción de dato listo` si INT1 no está conectado.
