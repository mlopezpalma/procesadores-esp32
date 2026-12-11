# Prueba en placa — 33b-tm1637-a-mano

## Material
- Una placa de cualquier variante.
- Un módulo de 4 dígitos con TM1637 (con dos puntos centrales).
- Opcional: un analizador lógico de 8 canales.

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND |
| CLK | GPIO25 | GPIO4 | GPIO4 | GPIO18 | GPIO10 |
| DIO | GPIO26 | GPIO5 | GPIO5 | GPIO19 | GPIO11 |

La hoja de datos del TM1637 solo da 5 V; a 3,3 V el módulo funciona fuera de ella (el capítulo lo explica). Para trabajar a 5 V, pon un traductor BSS138 en CLK y DIO.

## Pasos
1. Carga el programa y abre el monitor serie.
2. Mira el cronómetro durante 80 s.
3. Desconecta DIO un momento.
4. Opcional: captura CLK y DIO con PulseView a 4 MHz, exporta a CSV y ejecuta `python -m decodificadores tm1637 captura.csv` desde `repo/python`.

## Debe verse
- El cronómetro MM:SS cuenta desde 00:00 y los dos puntos parpadean una vez por segundo.
- El brillo cambia cada 10 s y recorre los 8 niveles.
- En el monitor: `00:12 brillo 1 ACK, … us`. Sin DIO: `SIN ACK`. Anota el tiempo de las tres tramas: (pendiente de medir en placa). El cálculo predice 705 µs más el tiempo de `digitalWrite`.
- El decodificador imprime `orden-datos 0x40`, `direccion 0xC0`, cuatro `dato` y `control 0x8…`, sin errores.
