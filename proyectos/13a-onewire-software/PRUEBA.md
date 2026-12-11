# PRUEBA — 13a-onewire-software

## Material
- Una placa ESP32 de cualquier variante.
- De dos a cuatro DS18B20 con alimentación propia y una resistencia de 4,7 kΩ.
- Analizador lógico (opcional).

## Conexiones
| Pin del sensor | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| GND | GND | GND | GND | GND | GND | GND |
| DQ | 4 | 4 | 4 | 4 | 6 | 4 |
| VDD | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| 4,7 kΩ | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 |

## Pasos
1. `pio run -e esp32 -t upload` (o el entorno de tu placa) y `pio device monitor`.
2. Anota las ROM que aparecen al arrancar.
3. Calienta un sensor con los dedos y mira cómo sube su temperatura.
4. Desconecta un sensor y reinicia: debe desaparecer de la lista.

## Debe verse
- `1-Wire por software en GPIO4` y una línea `ROM 28 … familia 0x28  CRC bien` por sensor.
- `N DS18B20 en el bus` con N igual al número de sensores.
- Cada segundo, `Sensor k: …°C` con cuatro decimales y valores de la temperatura ambiente (pendiente de medir en placa).
- Si falta la pull-up: `Nadie responde al reinicio` y `0 DS18B20 en el bus`.
