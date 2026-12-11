# PRUEBA — Caso 8 — Condición de carrera provocada

## Material
Placa ESP32 o S3 y, para comparar, C3 o C6. Sin montaje.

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
- «esperado 400000» en la cabecera.
- Cuatro filas con las dos tareas en el mismo núcleo y, en ESP32/S3, cuatro más con una en cada núcleo.
- «sin protección» con perdidos > 0 (sobre todo en 0/1); las otras tres filas con 0 perdidos y final = 400000.
- Ejecuta el programa tres veces (RESET) y anota si cambian los perdidos: deben cambiar.
