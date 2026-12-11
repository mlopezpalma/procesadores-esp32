# PRUEBA — Tarjeta microSD por SPI

## Material
Placa ESP32, S3, C3 o C6; módulo de tarjeta microSD para 3,3 V; tarjeta microSD de 32 GB o menos formateada en FAT32; 6 cables.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| CS | GPIO5 | GPIO10 | GPIO7 | GPIO18 |
| SCK | GPIO18 | GPIO12 | GPIO4 | GPIO21 |
| MOSI (DI) | GPIO23 | GPIO11 | GPIO6 | GPIO19 |
| MISO (DO) | GPIO19 | GPIO13 | GPIO5 | GPIO20 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |

## Pasos
1. Conecta la placa por USB y abre el proyecto en VS Code con PlatformIO.
2. Compila y sube: `pio run -e esp32 -t upload`, y abre el monitor: `pio device monitor -b 115200`.
3. Comprueba que los pines impresos en la primera línea coinciden con tu cableado.
4. **Copia la salida del monitor serie** en la hoja de pruebas del libro, con la placa y la fecha. Los números van a la tabla «Resultados medidos en placa» del capítulo 9.
5. Repite en cada placa disponible (esp32, esp32s3, esp32c3, esp32c6).

## Debe verse
- «SPI: SCK=… MISO=… MOSI=… CS=…» con los pines de la tabla.
- «Tarjeta SDHC/SDXC de … MB» (o SD) y los MB usados.
- «Escritura … KB/s, lectura … KB/s».
- «registro.csv: N bytes», que crece en cada RESET. Lee la tarjeta en el PC y comprueba el archivo.
