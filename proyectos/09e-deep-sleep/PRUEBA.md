# PRUEBA — Deep sleep, memoria RTC y causas del despertar

## Material
Placa ESP32, S2, S3, C3, C6 o H2. Para C3 y C6, un pulsador y una resistencia de 10 kΩ. Opcional: multímetro para medir la corriente.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| Pulsador a GND y 10 kΩ a 3V3 | GPIO0 (BOOT) | GPIO0 (BOOT) | GPIO4 | GPIO2 |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Deja que despierte dos veces por tiempo y después pulsa el botón mientras duerme. Si puedes, mide la corriente despierto y dormido alimentando la placa por 3V3 con el multímetro en serie, y apúntala. En S3/C3/C6 con USB nativo, el puerto puede desaparecer al dormir: vuelve a abrir el monitor.
4. **Copia la salida del monitor serie** en la hoja de pruebas del libro, con la placa y la fecha. Los números van a la tabla «Resultados medidos en placa» del capítulo 9.
5. Repite en cada placa disponible (esp32, esp32s2, esp32s3, esp32c3, esp32c6, esp32h2).

## Debe verse
- Primer arranque: «Despertar 1, causa: encendido o RESET».
- Cada 10 s: «Despertar N, causa: temporizador» y «Dormido en total» que sube 10 s cada vez.
- Al pulsar: «causa: EXT0 (un pin RTC)» (ESP32, S2, S3) o «causa: GPIO» (C3, C6). En el H2, «Botón no disponible».
- La lista de pines que pueden despertar y los ms que estuvo despierto.
