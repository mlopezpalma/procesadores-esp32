# Prueba en placa — 10c-rs485-semiduplex

## Material
- Dos placas (pueden ser de variantes distintas) y dos cables USB.
- Dos módulos transceptores RS-485 **de 3,3 V** (MAX3485, SP3485 o similares). Los módulos con MAX485 de 5 V no son adecuados para 3,3 V.
- Dos resistencias de 120 Ω (si los módulos no la llevan ya) y un par trenzado para A y B.
- Un cable de masa común entre las dos placas.

## Conexiones
| Señal del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| RO (salida del receptor) | GPIO26 | GPIO18 | GPIO4 | GPIO4 | GPIO6 | GPIO10 |
| DI (entrada del emisor) | GPIO27 | GPIO17 | GPIO5 | GPIO5 | GPIO7 | GPIO11 |
| DE y /RE (unidos) | GPIO25 | GPIO16 | GPIO6 | GPIO6 | GPIO3 | GPIO12 |
| Rol: a GND = esclava | GPIO23 | GPIO21 | GPIO7 | GPIO7 | GPIO2 | GPIO22 |
| VCC / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND |

Entre módulos: A con A, B con B, masa con masa, y 120 Ω entre A y B en cada extremo.

## Pasos
1. Carga el programa en las dos placas.
2. En una de ellas une el pin de rol a GND: será la esclava. Reiníciala.
3. Abre un monitor serie para cada placa.
4. Quita una de las dos resistencias de 120 Ω y luego cruza A con B: anota qué pasa.

## Debe verse
- Maestra: `respuesta «n=12 t=34s» en … µs`, dos veces por segundo.
- Esclava: `pregunta «?12» -> «n=12 t=34s»`.
- Con A y B cruzados: `sin respuesta (… fallos)` en la maestra.
- El tiempo de respuesta y el efecto de quitar la terminación con un cable corto quedan (pendiente de medir en placa).
