# Prueba en placa — 11c-dos-dispositivos

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo BME280 (SDO a GND, dirección 0x76) y un MPU6050 (AD0 a GND, 0x68).
- Opcional: analizador lógico de 8 canales y PulseView.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA de los dos módulos | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL de los dos módulos | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC de los dos módulos | 3V3 | 3V3 | 3V3 | 3V3 |
| GND de los dos módulos | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Inclina la placa del MPU6050 y calienta el BME280 con el dedo.
3. Pon SDO del BME280 a 3V3 (dirección 0x77) y reinicia.

## Debe verse
- `BME280: listo` y `MPU6050: listo`.
- Una línea por segundo, alternando `100 kHz` y `400 kHz`, con el tiempo de la lectura de 14 bytes, la aceleración (≈ 1 g en el eje vertical) y la temperatura.
- Tiempos medidos a 100 y 400 kHz: (pendiente de medir en placa). El capítulo predice ≈ 1,56 ms y ≈ 390 µs sin huecos entre bytes.
- Con SDO a 3V3: `BME280: NO` (ahora está en 0x77).
