# Prueba en placa — 36a-cyd-resistiva

## Material
- ESP32-2432S028R («Cheap Yellow Display», CYD), entorno `cyd`; o una placa ESP32 / ESP32-S3 con un módulo ILI9341 + XPT2046 de 2,8" (entornos `esp32` y `esp32s3`).
- Un puntero de plástico (el lápiz que trae el módulo) y un polímetro.

## Conexiones
| Señal del módulo | CYD / ESP32 | S3 |
|---|---|---|
| LCD SCK / MOSI / MISO | 14 / 13 / 12 | 12 / 11 / 13 |
| LCD DC / CS / LED | 2 / 15 / 21 | 9 / 10 / 14 |
| T_CLK / T_DIN / T_DO | 25 / 32 / 39 | 4 / 5 / 6 |
| T_CS / T_IRQ | 33 / 36 | 7 / 15 |
| VCC / GND | 3V3 / GND | 3V3 / GND |

En el CYD todo va por dentro: solo hay que enchufar el USB.

## Pasos
1. Mide con el polímetro la resistencia entre X+ y X− del panel (sin alimentar) y cámbiala en `R_CAPA_X`.
2. Sube el programa con el botón BOOT pulsado al arrancar (fuerza la calibración). Toca el centro de las tres cruces.
3. Copia las líneas `CAL …` del monitor en un archivo y ejecuta `python -m tactil.calibracion archivo.txt` desde `repo/python`: los coeficientes deben coincidir con los que imprime la placa.
4. Dibuja con el puntero; desliza a izquierda o derecha para borrar; toca, mantén pulsado y arrastra.

## Debe verse
- Tres líneas `CAL 0 32 24 …`, `CAL 1 288 120 …`, `CAL 2 160 216 …` y los seis coeficientes.
- El trazo amarillo sale debajo del puntero en toda la pantalla (error a medir: pendiente de medir en placa).
- En el monitor, `gesto: toque`, `larga`, `izquierda`… y cada medio segundo la línea con crudos, Z1, Z2, R e IRQ = 0 mientras se toca.
- Al apretar más fuerte, R baja. Si no hay dedo, IRQ vale 1.
