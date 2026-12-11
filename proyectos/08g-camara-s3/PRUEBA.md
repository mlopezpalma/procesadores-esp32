# PRUEBA — Caso 7 — Cámara: captura y compresión JPEG en núcleos distintos

## Material
Placa ESP32-S3 (o ESP32). Sin cámara: los fotogramas se simulan en memoria; la compresión JPEG es la real.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| — | ninguna | ninguna | — | — |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32s3 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Pulsa RESET si no ves la cabecera; el programa mide una sola vez, en `setup()`.
4. **Copia la salida completa del monitor serie** en la hoja de pruebas del libro, con el nombre de la placa y la fecha. Esos números son los que van a la tabla «Resultados medidos en placa» del capítulo 8.
5. Repite en cada placa disponible (esp32s3, esp32).

## Debe verse
- Línea con los ms de captura, los ms de JPEG y los bytes de un fotograma comprimido (algunos miles).
- «1 núcleo: … fps» y «2 núcleos: … fps (aceleración …)», con aceleración entre 1 y 2.
- «Caudal de JPEG: … kB/s».
