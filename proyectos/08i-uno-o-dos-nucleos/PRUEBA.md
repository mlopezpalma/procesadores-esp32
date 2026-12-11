# PRUEBA — Caso 9 — El mismo programa en uno y dos núcleos

## Material
Todas las placas disponibles: ESP32, S3, C3 y C6. Sin montaje.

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
- Cabecera con el chip, los núcleos, la frecuencia y `CONFIG_ARDUINO_RUNNING_CORE` (1 en ESP32/S3, 0 en C3/C6).
- «Primos < 300000: 25997» con 1 tarea y, en ESP32/S3, también con 2 tareas y menos tiempo.
- En ESP32/S3: «esp_ipc_call: la función corrió en el núcleo 0».
- En el C6: el aviso de que el núcleo LP no se puede programar desde el núcleo Arduino 3.3.13.
