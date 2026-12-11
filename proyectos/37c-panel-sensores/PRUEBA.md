# Prueba en placa — 37c-panel-sensores

## Material
- CYD o ESP32-S3 con módulo ILI9341 + XPT2046 (como 37a). Los sensores son simulados.

## Conexiones
| Señal | CYD | S3 |
|---|---|---|
| Pantalla y táctil | internas | las de `36a-cyd-resistiva/PRUEBA.md` |

## Pasos
1. Sube el programa y abre el monitor.
2. Recorre las cuatro pestañas.
3. Anota el % de LVGL en la pestaña de la gráfica y en la de la tabla.

## Debe verse
- La gráfica avanza 10 puntos por segundo; el medidor, la rejilla y la tabla se actualizan.
- Cada segundo: `núcleo 1  LVGL …%  volcados …  px …` (pendiente de medir en placa). El núcleo debe ser 1.
