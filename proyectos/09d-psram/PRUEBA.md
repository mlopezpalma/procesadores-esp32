# PRUEBA — PSRAM frente a SRAM interna

## Material
Una placa con PSRAM: ESP32-WROVER, ESP32-S2 con PSRAM o ESP32-S3 N8R2/N8R8/N16R8. Una placa sin PSRAM también sirve para la primera fila. Sin montaje.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| — | ninguna | ninguna | — | — |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Si tu S3 es de PSRAM octal (R8) y el programa dice «PSRAM: no», añade `board_build.arduino.memory_type = qio_opi` al entorno y repite.
4. **Copia la salida del monitor serie** en la hoja de pruebas del libro, con la placa y la fecha. Los números van a la tabla «Resultados medidos en placa» del capítulo 9.
5. Repite en cada placa disponible (esp32, esp32s2, esp32s3).

## Debe verse
- La SRAM interna libre y su bloque mayor.
- «PSRAM: sí, … KB en total».
- Cuatro filas con MB/s de `memset` y `memcpy`; las que tocan la PSRAM, más lentas que «SRAM → SRAM».
- Sin PSRAM: una sola fila y el aviso.
