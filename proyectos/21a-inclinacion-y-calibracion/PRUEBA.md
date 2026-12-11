# Prueba en placa — 21a-inclinacion-y-calibracion

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo MPU6050 (GY-521) con AD0 a GND (dirección 0x68).
- Un cubo o una caja de caras planas y escuadradas para apoyar la placa.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |

## Pasos
1. Pega la placa del sensor a una cara del cubo, con sus ejes paralelos a las aristas.
2. Sube el programa y abre el monitor serie a 115 200 baudios.
3. Pon el cubo con el eje que pide el programa hacia arriba, espera a que esté quieto y envía `c`. Repite las seis posiciones.
4. Copia las seis líneas CSV a `medias.csv` y ejecuta `python -m imu calibrar medias.csv` desde `repo/python`.

## Debe verse
- Una línea cada 200 ms con `|a|` ≈ 1 g y los ángulos; en reposo sobre la mesa, alabeo y cabeceo cerca de 0° y la inclinación cerca de 0°.
- Tras cada `c`, la media de la posición: ≈ +1 g o −1 g en el eje vertical y ≈ 0 g en los otros dos.
- Al final, el offset en mg y la escala de cada eje, y la línea CSV. Valores medidos: (pendiente de medir en placa).
- En Python, M cerca de la identidad, b de unas decenas de mg como mucho y el residuo máximo tras corregir de pocos mg.
