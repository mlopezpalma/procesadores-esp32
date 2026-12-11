# PRUEBA — Caso 2 — Adquisición a 10 kHz sin jitter

## Material
Placa ESP32 o S3 (y C3 o C6 para comparar). Opcional: una resistencia de 10 kΩ. Opcional: una red WiFi con sus datos en `include/secretos.h` (copia de `secretos.ejemplo.h`).

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| Entrada (opcional, 10 kΩ a GND) | GPIO4 | GPIO4 | GPIO4 | GPIO6 |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Pulsa RESET si no ves la cabecera; el programa mide una sola vez, en `setup()`.
4. **Copia la salida completa del monitor serie** en la hoja de pruebas del libro, con el nombre de la placa y la fecha. Esos números son los que van a la tabla «Resultados medidos en placa» del capítulo 8.
5. Repite en cada placa disponible (esp32, esp32s3, esp32c3, esp32c6).

## Debe verse
- Cabecera con el chip, los núcleos y el tipo de carga de red: «UDP» si conectó o «escaneos» si no.
- Una fila por escenario (cinco en ESP32/S3, tres en C3/C6) con media, sigma, mínimo, máximo, jitter y muestras tarde.
- La media de todas las filas, muy cerca de 100 µs.
- Con la tarea en el núcleo 1, el jitter con red parecido al de sin red; con la tarea en el núcleo 0 y red, mayor.
- Última línea con los datagramas o escaneos generados (distinto de 0).
