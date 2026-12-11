# Prueba en placa — 21f-imu-dos-nucleos

## Material
- Una placa ESP32 o S3 (dos núcleos) y, para comparar, una C3 o C6 (un núcleo).
- Un módulo MPU6050 (opcional: sin él, el programa simula los datos).

## Conexiones
| Pin del módulo | ESP32 | S3 | C3 / C6 |
|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 |
| SCL | GPIO22 | GPIO9 | GPIO7 |
| VCC | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND |

## Pasos
1. Sube el programa a la placa de dos núcleos y abre el monitor serie durante 30 s.
2. Repite con la placa de un núcleo.
3. Desconecta el MPU6050 y reinicia: debe pasar a datos simulados.

## Debe verse
- `MPU6050 a 1 kHz` o `Sin MPU6050: datos simulados`.
- Una línea por segundo: `núcleos 1/0` en ESP32 y S3 o `0/0` en C3 y C6, unas 1000 muestras/s, `perdidas 0`, la ocupación máxima de la cola, el tiempo de proceso por muestra y el peor intervalo entre muestras.
- Comparación de los dos chips (muestras, pérdidas, peor intervalo): (pendiente de medir en placa).
