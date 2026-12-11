# Prueba en placa — 20h-bus-ambiental

Siete sensores en un bus I2C.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Los módulos que tengas de: BME280, BME680, SHT31, AHT20, SCD40, BH1750 y VEML7700. Basta uno.
- Una placa de prototipos y cables cortos (menos de 50 cm de bus en total).
- Un polímetro para medir la Rp equivalente.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC de todos | 3V3 | 3V3 | 3V3 | 3V3 |
| GND de todos | GND | GND | GND | GND |
| SDO del BME280 / BME680 | GND (0x76) / 3V3 (0x77) | ídem | ídem | ídem |
| ADDR del SHT31 / BH1750 | GND (0x44 / 0x23) | ídem | ídem | ídem |

## Pasos
1. Sin alimentación, mide la resistencia entre SDA y 3V3: es la Rp equivalente de todos los módulos.
2. Sube el programa y comprueba la lista de sensores encontrados.
3. Deja todo 30 min y compara las temperaturas y humedades.
4. Quita un módulo con el programa en marcha y reinicia.

## Debe verse
- La lista `0x76 BME280 sí` … con `--` en los que faltan, y una línea CSV cada 5 s con `nan` en lo que no hay.
- Las cuatro o cinco temperaturas, dentro de ±1 °C entre sí tras 30 min; las humedades, dentro de unos pocos %HR. El SCD40 lee más alto si no se corrige su desplazamiento (capítulo).
- `ciclo_ms`, unos cientos de ms (lo domina la medida del BME680): (pendiente de medir en placa).
- Rp equivalente medida: (pendiente de medir en placa); con siete módulos de 10 kΩ, el capítulo predice ≈ 1,43 kΩ.
