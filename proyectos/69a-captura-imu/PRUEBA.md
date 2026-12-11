# Prueba en placa — 69a-captura-imu

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2 y un MPU6050 (GY-521) con AD0 a GND.
- Una pulsera o una cinta para sujetar la placa y el sensor a la muñeca.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND y AD0 | GND | GND | GND | GND |

## Pasos
1. Sube el programa. Cierra el monitor serie (el puerto lo usará Python).
2. Desde `repo/python`: `python -m tinyml.capturar --puerto /dev/ttyUSB0 --clase reposo --n 20 gestos.csv`.
3. Repite con `sacudida`, `círculo`, `giro` y `golpe`.
4. `python -m tinyml.capturar --resumen gestos.csv`.

## Debe verse
- En cada ventana, `guardada: |a| medio = …`, cerca de 1 g en reposo.
- El resumen con 20 ventanas por clase.
- Con el monitor serie, tras `g`: `# 3…`, `# 2…`, `# 1…`, `# ¡ya!`, `VENTANA 64 6`, 64 líneas y `FIN`.
