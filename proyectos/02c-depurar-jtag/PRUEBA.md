# Prueba en placa — 02c-depurar-jtag

## Material
- Placa S3, C3, C6 o H2 con su cable USB al conector USB nativo (JTAG integrado).
- Para ESP32 o S2: sonda ESP-Prog o compatible.

## Conexiones
| Señal JTAG | ESP32 | S2 | S3, C3, C6, H2 |
|---|---|---|---|
| TDI, TCK, TMS, TDO | GPIO12–15 a la sonda | GPIO39–42 a la sonda | por USB, sin cables |
| GND | GND de la sonda | GND de la sonda | — |

## Pasos
1. Sube el programa y abre el monitor: anota la media impresa y las dos direcciones.
2. Lanza PIO Debug con el entorno de la placa; pon un punto de ruptura en la línea 26.
3. Vigila `i`, `suma` y `datos.lecturas[i]`; avanza con F5 hasta `i = 10`.
4. Corrige `<=` por `<` en la línea 25, sube de nuevo y abre el monitor.

## Debe verse
- Antes de corregir: «Media = 155.0», porque el bucle suma también `centinela` (1000); las dos direcciones distan 40 bytes.
- En el depurador: la ejecución se para en `setup()` y luego en la línea 26; con `i = 10`, `datos.lecturas[i]` muestra 1000, que no es una lectura.
- Después de corregir: «Media = 55.0».
