# PRUEBA — 14e-dma-latencia

## Material
- Una placa ESP32 de cualquier variante. No hace falta conectar nada (opcional: el MAX98357 de 14b).

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| BCLK (opcional) | 26 | 5 | 5 | 4 | 18 | 10 |
| WS (opcional) | 25 | 6 | 6 | 5 | 19 | 11 |
| DOUT (opcional) | 22 | 7 | 7 | 6 | 20 | 12 |

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Pulsa EN para repetir la medida y anota las cuatro líneas.

## Debe verse
- Una línea por configuración: `2 x  64 tramas: aviso cada … us, write esperó … us`.
- El periodo de los avisos debe estar cerca de la duración de un búfer de la tabla del capítulo: 4000 µs para 64 tramas, 15 000 µs para 240 y unos 31 940 µs para 511 (pendiente de medir en placa).
- La espera de la escritura con la cola llena no debe pasar de la duración de un búfer.
