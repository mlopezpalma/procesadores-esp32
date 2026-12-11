# PRUEBA — 12c-caudal-spi

## Material
- Una placa ESP32 de cualquier variante del libro.
- Un cable de puente de menos de 10 cm.

## Conexiones
| Puente | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| MOSI con MISO | 23–19 | 35–37 | 11–13 | 7–5 | 7–2 | 5–0 |

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Apunta la tabla de una vuelta en la hoja de pruebas.
3. Cambia el puente por uno de 30 cm y repite.

## Debe verse
- Una tabla con 15 filas: 5 frecuencias × 3 maneras, con microsegundos, MB/s y errores.
- `errores` a 0 en las frecuencias bajas. A 40 y 80 MHz pueden aparecer errores, porque el bus pasa por la matriz GPIO y por el cable (pendiente de medir en placa).
- La manera «4096 B» es la más rápida y «transfer()» la más lenta.
- En el H2 la frecuencia real queda por debajo de 80 MHz (su reloj de SPI es de 48 MHz).
