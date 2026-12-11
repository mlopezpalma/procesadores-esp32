# PRUEBA — LittleFS: configuración, registro y velocidad

## Material
Cualquier placa del libro con 4 MB de flash o más. Sin montaje.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| — | ninguna | ninguna | ninguna | ninguna |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload` y la imagen de `data/` con `pio run -e esp32 -t uploadfs`, y abre el monitor: `pio device monitor -b 115200`.
3. Pulsa RESET dos veces para ver crecer `registro.csv`.
4. **Copia la salida del monitor serie** en la hoja de pruebas del libro, con la placa y la fecha. Los números van a la tabla «Resultados medidos en placa» del capítulo 9.
5. Repite en cada placa disponible (esp32, esp32s2, esp32s3, esp32c3, esp32c6, esp32h2).

## Debe verse
- «config.json: {"nombre": "nodo-cap09", …}» (si no se subió la imagen, el aviso «Sin /config.json»).
- «registro.csv: N bytes», que crece en cada arranque.
- «Escritura … KB/s, lectura … KB/s»: la lectura, mucho más rápida que la escritura.
- La lista de archivos y «Usado … de … bytes».
