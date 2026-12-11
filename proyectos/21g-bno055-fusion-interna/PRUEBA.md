# Prueba en placa — 21g-bno055-fusion-interna

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo BNO055 en I2C (dirección 0x28; ADR a GND).

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Deja la placa quieta unos segundos (calibra el giróscopo), inclínala en varias posiciones (acelerómetro) y dibuja ochos en el aire (magnetómetro).
3. Gira la placa sobre la mesa y mira el rumbo.

## Debe verse
- Diez líneas por segundo con rumbo, alabeo, cabeceo, el cuaternión y `cal S… G… A… M…`.
- Los cuatro estados de calibración suben hasta 3. El tiempo que tardan: (pendiente de medir en placa).
- Si el módulo no lleva cristal de 32 kHz, comenta `setExtCrystalUse(true)`.
