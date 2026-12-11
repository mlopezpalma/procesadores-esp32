# Prueba en placa — 21e-fusion-de-sensores

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo MPU6050 (GY-521) con AD0 a GND.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa con la placa quieta sobre la mesa y abre el monitor serie.
2. No la muevas durante los 2 s de calibración del giróscopo.
3. Inclínala despacio unos 30° y vuelve; después sacúdela de lado a lado sin girarla.
4. Guarda la salida en un archivo y dibújala con Python, o usa el trazador serie de PlatformIO.

## Debe verse
- `Coste por paso (µs)` de los tres filtros (pendiente de medir en placa).
- El sesgo del giróscopo en °/s (pendiente de medir en placa; la hoja de datos admite hasta ±20 °/s).
- 50 líneas CSV por segundo. En reposo, los cuatro pares de ángulos casi iguales.
- Al sacudir sin girar, los ángulos del acelerómetro (`acel_a`, `acel_c`) saltan varios grados y los de los filtros apenas se mueven.
