# Prueba en placa — 23a-gps-tinygps

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo GPS NEO-6M, NEO-M8N o ATGM336H con su antena (9600 baudios de fábrica).
- Un sitio con cielo despejado (una ventana sirve para probar; dentro de un edificio puede no haber fijo).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX del GPS → RX del ESP32 | GPIO26 | GPIO18 | GPIO4 | GPIO3 | GPIO2 | GPIO10 |
| RX del GPS ← TX del ESP32 | GPIO27 | GPIO17 | GPIO5 | GPIO10 | GPIO3 | GPIO11 |
| VCC del módulo | 3V3 o 5V (según el módulo) | ídem | ídem | ídem | ídem | ídem |
| GND | GND | GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie a 115200 baudios.
2. Deja la antena (cerámica hacia arriba) junto a una ventana o en el exterior y espera el primer fijo; anota el tiempo.
3. Escribe `c` y pulsa Intro: verás las frases NMEA crudas. Vuelve a escribir `c` para salir.
4. Reinicia la placa sin quitar la alimentación al GPS y anota el tiempo hasta el fijo (arranque en caliente).

## Debe verse
- Antes del fijo: `Sin posición. Satélites: …  Caracteres: …` con los caracteres creciendo y `Frases con error de suma: 0`.
- Con fijo: latitud y longitud de tu sitio, altitud, velocidad cerca de 0 km/h en reposo, satélites ≥ 4, HDOP y hora UTC.
- Tiempo hasta el primer fijo en frío y en caliente: (pendiente de medir en placa). La hoja de datos del NEO-6M da 27 s y 1 s.
- Si `Caracteres` se queda en 0: TX y RX cruzados o baudios distintos.
