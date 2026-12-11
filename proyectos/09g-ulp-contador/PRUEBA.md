# PRUEBA — El coprocesador ULP cuenta mientras la CPU duerme

## Material
Placa ESP32, S2 o S3 (las variantes con ULP-FSM). Sin montaje. Opcional: multímetro.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| — | ninguna | ninguna | — | — |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Mide con un cronómetro el tiempo entre dos despertares. Si puedes, mide la corriente mientras duerme con el ULP en marcha.
4. **Copia la salida del monitor serie** en la hoja de pruebas del libro, con la placa y la fecha. Los números van a la tabla «Resultados medidos en placa» del capítulo 9.
5. Repite en cada placa disponible (esp32, esp32s2, esp32s3).

## Debe verse
- Primer arranque: «Arranque en frío: cargo el programa del ULP».
- Unos 5 s después y cada 5 s: «Despertar N por el ULP: contador = 50», con N que sube de uno en uno.
