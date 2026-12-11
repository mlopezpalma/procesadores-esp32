# Prueba en placa — 37a-lvgl-base

## Material
- CYD (entorno `cyd`) o ESP32-S3 con módulo ILI9341 + XPT2046 de 2,8" (entorno `esp32s3`, conexiones de 36a).
- Recomendado: haber pasado antes 36a, que guarda la calibración en NVS (`tactil/afin`). Si no, se usa una calibración por defecto aproximada.

## Conexiones
| Señal | CYD | S3 |
|---|---|---|
| Pantalla y táctil | internas | las de `36a-cyd-resistiva/PRUEBA.md` |

## Pasos
1. Sube el programa y abre el monitor.
2. Pulsa el botón y mueve el deslizador.
3. Anota los valores del monitor con la pantalla quieta y moviendo el deslizador.

## Debe verse
- «Hola, LVGL 9», un botón y un deslizador; el contador sube al pulsar.
- Abajo a la derecha, el monitor de rendimiento de LVGL (fps y % de CPU).
- En el monitor serie, una línea por segundo: `volcados/s … píxeles/s … µs en flush …`. Con la pantalla quieta, 0 volcados; al mover el deslizador, solo la zona que cambia (valores: pendiente de medir en placa).
