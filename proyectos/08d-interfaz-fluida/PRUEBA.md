# PRUEBA — Caso 4 — Interfaz fluida y fusión de sensores

## Material
Placa ESP32 o S3 (y C3 o C6 para comparar). Sin pantalla ni IMU: los dos se simulan en memoria.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| — | ninguna | ninguna | ninguna | ninguna |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Pulsa RESET si no ves la cabecera; el programa mide una sola vez, en `setup()`.
4. **Copia la salida completa del monitor serie** en la hoja de pruebas del libro, con el nombre de la placa y la fecha. Esos números son los que van a la tabla «Resultados medidos en placa» del capítulo 8.
5. Repite en cada placa disponible (esp32, esp32s3, esp32c3, esp32c6).

## Debe verse
- Línea «Coste» con los µs por paso de fusión y los ms por fotograma.
- Fila A con un peor jitter del orden del tiempo de un fotograma.
- Fila B con jitter pequeño y algo menos de fps que sin fusión.
- En ESP32/S3, fila C con los fps mayores y jitter pequeño; unos 3000 pasos de fusión en cada montaje (3 s a 1 kHz).
