# Prueba en placa — 11e-esclavo-i2c

## Material
- Dos placas: la placa A hace de maestro con el proyecto 11b y la placa B, de esclavo con este proyecto.
- Dos resistencias de 4,7 kΩ (*pull-up* de SDA y SCL a 3V3: ninguna placa ESP32 las lleva).

## Conexiones
| Señal | Placa A (maestro, 11b) | Placa B (esclavo, 11e) |
|---|---|---|
| SDA | SDA de su variante (GPIO21, 8, 6 o 12) | SDA de su variante |
| SCL | SCL de su variante (GPIO22, 9, 7 o 22) | SCL de su variante |
| GND | GND | GND (común, imprescindible) |
| Pull-up | 4,7 kΩ de SDA a 3V3 y 4,7 kΩ de SCL a 3V3, una sola vez | — |

## Pasos
1. Sube 11e a la placa B y 11b a la placa A. Abre los dos monitores serie.
2. En el monitor de A escribe `28 00 6`.
3. Escribe `28 08 A5 w`.
4. Escribe `28 08 8`.

## Debe verse
- En B: `Esclavo 0x28: sí`.
- En A, cada 2 s: `0x28[0x00]: 5A nn tt tt tt tt`, con `nn` que crece de uno en uno y los cuatro bytes de `millis()` cambiando.
- Tras la escritura, en B: `Registros 0x08-0x0F: A5 00 00 …`; y en A, `0x28[0x08]: A5 00 …`.
- Con un ESP32 clásico como esclavo, la respuesta es la preparada en la última escritura del puntero: los valores de tiempo pueden ir una lectura por detrás.
