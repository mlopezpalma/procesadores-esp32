# Prueba en placa — 11a-escaner-i2c

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Uno o varios módulos I2C de 3,3 V (MPU6050, BME280, OLED SSD1306…).
- Dos resistencias de 4,7 kΩ si el módulo no lleva *pull-up* (casi todos la llevan).

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |

## Pasos
1. `pio run -e <entorno> -t upload` y `pio device monitor`.
2. Con el módulo conectado, espera el primer barrido.
3. Quita el cable de VCC del módulo y espera el siguiente barrido.
4. Quita la *pull-up* (o usa un módulo sin ella) y reinicia.

## Debe verse
- `Reposo: SDA=1 SCL=1` y una línea por dispositivo, por ejemplo `0x68  MPU6050 o DS3231`, y `1 dispositivo(s)`.
- Sin alimentación en el módulo: `0 dispositivo(s)`.
- Sin *pull-up*: `Linea a 0` o niveles que cambian entre reinicios, y ningún dispositivo o errores 5 (tiempo agotado).
- Anota el tiempo del barrido (`Barrido en … ms`): (pendiente de medir en placa).
