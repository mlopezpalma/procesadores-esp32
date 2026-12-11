# PRUEBA — Particiones, NVS y escritura directa en flash

## Material
Cualquier placa del libro con 4 MB de flash o más. Sin montaje.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| — | ninguna | ninguna | ninguna | ninguna |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Pulsa RESET tres veces y copia las cuatro salidas.
4. **Copia la salida del monitor serie** en la hoja de pruebas del libro, con la placa y la fecha. Los números van a la tabla «Resultados medidos en placa» del capítulo 9.
5. Repite en cada placa disponible (esp32, esp32s2, esp32s3, esp32c3, esp32c6, esp32h2).

## Debe verse
- La tabla de particiones con `app0`, `app1`, `nvs`, `otadata`, `littlefs`, `registro` y `coredump`, con las direcciones del CSV (`registro` en 0x3d0000, 128 KB).
- «Arranque número N» que sube en cada RESET; «ganancia guardada 1.000» en el primer arranque y 1.234 en los siguientes.
- «Registro N escrito en 0x3d…» con N que sube de uno en uno y la dirección 16 bytes más allá cada vez.
