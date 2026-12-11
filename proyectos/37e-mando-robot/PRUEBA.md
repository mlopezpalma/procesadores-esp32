# Prueba en placa — 37e-mando-robot

## Material
- CYD o ESP32-S3 con módulo ILI9341 + XPT2046 (como 37a). El robot es simulado.

## Conexiones
| Señal | CYD | S3 |
|---|---|---|
| Pantalla y táctil | internas | las de `36a-cyd-resistiva/PRUEBA.md` |

## Pasos
1. Sube el programa y abre el monitor.
2. Arrastra el pomo de la palanca hacia arriba, a los lados y suéltalo.
3. Pulsa PARAR mientras empujas la palanca.

## Debe verse
- Diez tramas por segundo `V,<v>,<w>` en el monitor; al soltar, `V,0.00,0.00`.
- El punto rojo se mueve por el mapa y la pose cambia.
- Si se cuelga la interfaz (prueba: comenta `enlaceEnviar` en `loop`), el robot simulado se para a los 500 ms.
