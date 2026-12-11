# Prueba en placa — 23h-corriente-ina219

## Material
- Una placa de cualquier variante y un módulo INA219 (el de Adafruit lleva una *shunt* de 0,1 Ω).
- Una carga conocida: una resistencia de 47 Ω y 1 W, o un LED con su resistencia, alimentada desde 5 V.
- Un polímetro para comparar.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC (VIN) | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| VIN+ | + de la fuente de la carga (5 V) | | | |
| VIN− | + de la carga | | | |

La masa de la carga va a la GND común. El INA219 mide en el lado alto: la corriente entra por VIN+ y sale por VIN−.

## Pasos
1. Sube el programa sin carga y mira la corriente (debe estar cerca de 0).
2. Conecta la resistencia de 47 Ω a 5 V y compara con el polímetro en serie.

## Debe verse
- `Bus 5.0xx V  Shunt 10.xx mV  I 10x.x mA (a mano 10x.x)  P 5xx mW` con 47 Ω (5 V / 47 Ω ≈ 106 mA; la cifra real depende de la fuente).
- La energía `E` crece de forma constante con la carga fija (P · tiempo).
- Diferencia de corriente con el polímetro: (pendiente de medir en placa).
