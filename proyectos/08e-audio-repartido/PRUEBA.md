# PRUEBA — Caso 5 — Audio: FIR y FFT en núcleos distintos

## Material
Placa ESP32 o S3 (y C3 o C6 para comparar). Sin micrófono: la captura se simula.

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
- Línea con los µs por bloque de captura, FIR y FFT y «llegan 187.5 bloques/s».
- Fila «1 núcleo» con bloques/s, factor sobre el tiempo real y carga.
- En ESP32/S3, una fila «2 núcleos: …» con el reparto elegido y más bloques/s que con uno.
- «Pico detectado: 937 Hz (tono de 1000 Hz)».
