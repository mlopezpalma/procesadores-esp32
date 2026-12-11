# Prueba en placa — 69c-vibraciones-anomalias

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2 y un módulo ICM-42688-P con su pin INT1.
- Un motor pequeño o un ventilador de PC, y un trozo de cinta o plastilina para desequilibrarlo.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO7 | GPIO22 |
| INT1 | GPIO4 | GPIO4 | GPIO4 | GPIO2 | GPIO4 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND y AD0 | GND | GND | GND | GND | GND |

## Pasos
1. Pega el sensor a la carcasa del motor con el eje z perpendicular al eje de giro.
2. Sube el programa, abre el monitor serie y anota la autoprueba.
3. Con el motor sano, captura 200 ventanas con la orden `v` (o con un guion de Python) y vuelve a entrenar el autocodificador con ellas.
4. Pega la plastilina en un aspa: desequilibrio.

## Debe verse
- Autoprueba: `red_int8: 6 iguales`; en TFLite Micro, iguales o a ±1.
- Con el motor sano, una línea por segundo con `normal` y el error por debajo del umbral.
- Con el aspa desequilibrada, `rms` por encima del umbral y `ALARMA: vibración alta`.
- Con los umbrales del modelo sintético y un motor real distinto habrá falsas alarmas: es lo esperable hasta reentrenar con datos de tu máquina (pendiente de medir en placa).
