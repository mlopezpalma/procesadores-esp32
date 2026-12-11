# PRUEBA — 41d OTA desde el navegador con ElegantOTA

## Material
Placa con WiFi y un PC con navegador.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Crea `include/secretos.h` y sube el programa por USB.
2. Cambia `VERSION` a 1.0.1 y compila: `pio run -e <entorno>`.
3. Abre `http://placa.local/update`, entra con el usuario y la clave y elige `.pio/build/<entorno>/firmware.bin`.

## Debe verse
- En el monitor: «OTA: empieza», líneas de bytes y «OTA: bien en … ms».
- La placa reinicia y `http://placa.local/` dice «versión 1.0.1».
