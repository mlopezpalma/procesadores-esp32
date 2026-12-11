# Prueba en placa — 35d-tft-medidor-dos-nucleos

## Material
- Una placa ESP32 o S3 (dos núcleos); también funciona en S2, C3, C6 y H2 con un solo núcleo.
- El mismo TFT de 35a.

## Conexiones
| Pantalla | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| SCK (SCL) | 18 | 36 | 12 | 6 | 6 | 4 |
| MOSI (SDA) | 23 | 35 | 11 | 7 | 7 | 5 |
| MISO (SD) | 19 | 37 | 13 | 5 | 2 | 0 |
| CS | 4 | 34 | 10 | 10 | 18 | 1 |
| D/C | 27 | 33 | 14 | 4 | 19 | 2 |
| RST | 33 | 18 | 21 | 3 | 20 | 3 |
| BL (LED) | 32 | 21 | 47 | 1 | 21 | 10 |

## Pasos
1. Sube las fuentes: `pio run -e <entorno> -t uploadfs`.
2. Carga el programa y abre el monitor serie.
3. Repite en una placa de un núcleo (C3 o C6) y compara.

## Debe verse
- Arriba, `Temperatura (°C)` con letra suavizada (bordes grises, sin escalones) y el símbolo de grado.
- Un medidor de 270° con arco verde (rojo por encima de 40 °C), marcas cada 5 °C, la aguja naranja y el valor con un decimal en letra grande, que sube y baja despacio entre 10 y 40.
- El monitor: `loop() corre en el núcleo 1` en ESP32 y S3 (`0` en las de un núcleo) y cada 2 s `… imagenes/s; … muestras/s; valor …`. Las muestras deben estar cerca de 1000/s: (pendiente de medir en placa).
