# Prueba en placa — 11d-recuperar-bus

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo MPU6050 (AD0 a GND, 0x68) con sus *pull-up*.

## Conexiones
| MPU6050 | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Pulsa el botón de reinicio (EN/RST) para repetir la prueba.

## Debe verse
```
1. MPU6050 presente: 1
2. SDA tras el corte: 0
   MPU6050 presente: 0
  1 pulsos de reloj
3. Bus libre: 1
   MPU6050 presente: 1
```
- El número de pulsos depende de los bits del byte que estaba enviando el esclavo (entre 1 y 9).
- Si en el paso 2 sale `presente: 1`, el controlador de esa variante liberó el bus por sí mismo: anótalo (pendiente de medir en placa).
