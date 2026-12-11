# PRUEBA — Caso 3 — Pipeline sensor → filtro → envío

## Material
Placa ESP32 o S3 (y C3 o C6 para comparar). Cable USB. Sin montaje.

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
- Línea «Etapas (µs/bloque)» con los tres tiempos.
- Fila «1 núcleo» con caudal previsto y medido; el medido, algo por debajo del previsto.
- En ESP32/S3, fila «2 núcleos (filtro en 1)» y la aceleración medida, entre 1 y 2, y las muestras por segundo.
