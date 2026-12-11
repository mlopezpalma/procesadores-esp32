# PRUEBA — Caso 6 — Red neuronal en un núcleo y WiFi en el otro

## Material
Placa ESP32-S3 (o ESP32). Opcional: red WiFi con sus datos en `include/secretos.h`.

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
- Cabecera con el chip y «Red: UDP» o «Red: escaneos».
- Tres filas con inferencias por segundo, latencia media y máxima, datagramas y escaneos.
- «red + NN en núcleo 0»: menos inferencias por segundo y latencia máxima mucho mayor que «sin red».
- «red 0, NN en núcleo 1»: cifras parecidas a «sin red».
