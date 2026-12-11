# Prueba en placa — 34c-oled-grafica-sensor

## Material
- Una placa de cualquier variante y una OLED SSD1306 de 128 x 64 por I2C.
- Un potenciómetro de 10 kΩ (o una LDR con una resistencia de 10 kΩ en divisor).

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| Potenciómetro | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| Extremo 1 | 3V3 | 3V3 | 3V3 | 3V3 |
| Cursor | GPIO34 | GPIO1 | GPIO3 | GPIO1 |
| Extremo 2 | GND | GND | GND | GND |

## Pasos
1. Carga el programa.
2. Gira el potenciómetro despacio de un extremo al otro y vuelve.
3. Gíralo deprisa de un lado a otro durante 2 s.

## Debe verse
- Arriba, el valor en mV y el mínimo y el máximo de la ventana; abajo, la curva de los últimos 2,56 s, que avanza de derecha a izquierda.
- Al girar de un extremo a otro, la curva va de abajo (≈ 0 mV) a arriba (cerca de 3300 mV; el ADC no llega exacto a los extremos).
- El monitor imprime `dibujo + envío: … us` 10 veces por segundo: (pendiente de medir en placa).
