# Prueba en placa — 37b-termostato

## Material
- CYD o ESP32-S3 con módulo ILI9341 + XPT2046 (como 37a).

## Conexiones
| Señal | CYD | S3 |
|---|---|---|
| Pantalla y táctil | internas | las de `36a-cyd-resistiva/PRUEBA.md` |

## Pasos
1. Sube el programa.
2. Gira el arco de consigna, pulsa «Ajustes», activa «Modo económico», mueve la histéresis y vuelve.
3. Observa en el monitor la temperatura simulada y la caldera durante unos minutos.

## Debe verse
- Tildes y «°» bien dibujados («Histéresis», «Modo económico», «21,0 °C»).
- Las pantallas se deslizan al cambiar (300 ms).
- La llama aparece cuando la caldera enciende, y la temperatura oscila alrededor de la consigna con la banda de la histéresis.
- La misma interfaz se ve en el PC con `apps/lvgl-simulador` (README en el capítulo).
