# PRUEBA — Caso 10 — Exploración de E/S en un núcleo y comunicaciones en el otro

## Material
- Placa ESP32 o ESP32-S3 (dos núcleos).
- El montaje de 07d: 4 pulsadores, un potenciómetro de 10 kΩ y 4 LED con 330 Ω.
- Opcional: una red WiFi con sus datos en `include/secretos.h` (copia de `secretos.ejemplo.h`).

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| E1 marcha, E2 paro, E3, E4 → pulsador → GND | GPIO23, 22, 21, 19 | GPIO4, 5, 6, 7 |
| Cursor del potenciómetro | GPIO34 | GPIO1 |
| S1 a S4 → 330 Ω → LED → GND | GPIO18, 25, 26, 27 | GPIO15, 16, 17, 18 |
| Diagnóstico → sonda | GPIO33 | GPIO8 |

## Pasos
1. Compila y sube: `pio run -e esp32s3 -t upload`; abre el monitor: `pio device monitor -b 115200`.
2. Espera unos 17 s: el programa mide tres escenarios de 5 s. **Copia la tabla.**
3. Escribe `m` (marcha), `p` (paro) y `4` (cambia S4) y mira los LED.
4. Con red: abre `http://<IP>/` en el navegador y después `/marcha`, `/paro` y `/s4`.
5. Copia diez líneas de `núcleo 1, servicio` mientras recargas la página varias veces.
6. Repite en la otra placa.

## Debe verse
- Cabecera con el chip, «2 núcleos» y «UDP» o «escaneos».
- Tres filas: `sin red, núcleo 1`, `red, núcleo 0` y `red, núcleo 1`, con media, máximo, jitter, desbordes y avisos perdidos.
- El jitter de `red, núcleo 1` parecido al de `sin red, núcleo 1`; el de `red, núcleo 0`, mayor.
- Las órdenes por serie o por web cambian S1 y S4 igual que los pulsadores.
- La página `/` devuelve `E=… S=… A=…`.
