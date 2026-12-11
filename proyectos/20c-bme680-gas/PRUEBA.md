# Prueba en placa — 20c-bme680-gas

BME680: resistencia de gas.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo BME680.
- Un rotulador o un algodón con alcohol (para provocar un cambio).

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDO | 3V3 (0x77) | 3V3 | 3V3 | 3V3 |

## Pasos
1. Sube el programa y déjalo 30 min en una habitación ventilada (quemado inicial).
2. Escribe `b` para fijar la referencia.
3. Acerca el rotulador destapado a 5 cm del sensor durante 10 s y retíralo.

## Debe verse
- Una línea cada 3 s con `Rgas_kohm` (decenas a cientos de kΩ en aire limpio) y `R_sobre_Rref`.
- Durante los primeros minutos Rgas sube poco a poco: es el quemado.
- Con el rotulador, R/Rref baja claramente por debajo de 1 y se recupera en minutos.
- Valores medidos: (pendiente de medir en placa).
