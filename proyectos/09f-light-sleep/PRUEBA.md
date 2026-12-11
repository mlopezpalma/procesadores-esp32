# PRUEBA — Light sleep: dormir sin perder nada

## Material
Cualquier placa del libro. Se usa su botón BOOT. Sin montaje.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| Botón (ya en la placa) | GPIO0 (BOOT) | GPIO0 (BOOT) | GPIO9 (BOOT) | GPIO9 (BOOT) |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Deja pasar diez vueltas y luego pulsa BOOT un par de veces. No pulses BOOT mientras das RESET.
4. **Copia la salida del monitor serie** en la hoja de pruebas del libro, con la placa y la fecha. Los números van a la tabla «Resultados medidos en placa» del capítulo 9.
5. Repite en cada placa disponible (esp32, esp32s2, esp32s3, esp32c3, esp32c6, esp32h2).

## Debe verse
- Una línea cada 2 s: «N  tiempo  2000.x  …» con el exceso en µs (coste de dormir y despertar).
- Al pulsar BOOT: «N  botón  …» con menos de 2000 ms.
- El número de vuelta sigue creciendo: la RAM se conserva en *light sleep*.
