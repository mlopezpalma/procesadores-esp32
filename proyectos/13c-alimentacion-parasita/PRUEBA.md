# PRUEBA — 13c-alimentacion-parasita

## Material
- El montaje de 13a, pero con la pata VDD de cada sensor unida a GND.
- Uno o dos DS18B20 (cada uno consume hasta 1,5 mA del GPIO durante la conversión).

## Conexiones
| Pin del sensor | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| GND | GND | GND | GND | GND | GND | GND |
| DQ | 4 | 4 | 4 | 4 | 6 | 4 |
| VDD | GND | GND | GND | GND | GND | GND |
| 4,7 kΩ | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 | DQ–3V3 |

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Deja correr unas lecturas con la pull-up fuerte.
3. Escribe `d` y pulsa Intro para desactivarla; vuelve a escribir `d` para activarla.
4. Con el analizador, mide cuánto tarda en activarse la pull-up fuerte tras el último bit de 0x44 (debe ser ≤ 10 µs).

## Debe verse
- `Alimentación parásita: sí`.
- Con pull-up fuerte: `CRC bien  … °C` cada segundo (pendiente de medir en placa).
- Sin pull-up fuerte: `85 °C: valor de arranque, no hubo conversión` o `CRC MAL` (pendiente de medir en placa).
