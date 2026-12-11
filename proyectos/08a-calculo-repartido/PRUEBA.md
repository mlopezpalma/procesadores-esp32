# PRUEBA — Caso 1 — Cálculo repartido (Mandelbrot, criba y FFT)

## Material
Una placa ESP32 DevKit o ESP32-S3-DevKitC-1 y, para comparar, una C3 o C6. Cable USB de datos. No hace falta montaje.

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
- Cabecera con el modelo, «2 núcleo(s)» (ESP32, S3) o «1 núcleo(s)» (C3, C6) y «loop() en núcleo 1» (o 0 en C3/C6).
- Cuatro filas: `mandel-bloques`, `mandel-alterno`, `criba` y `fft`, con T1, T2, aceleración, p, Amdahl y eficiencia. En C3/C6, T2 y la aceleración salen como «-».
- La columna «Control» dice `ok` en las cuatro filas (en C3/C6 muestra la suma de control).
- `mandel-alterno` acelera más que `mandel-bloques`; criba y FFT, por debajo de 2 y cerca de la columna «Amdahl».
- Última línea: «Primos < 2·10⁶ esperados: 148933».
