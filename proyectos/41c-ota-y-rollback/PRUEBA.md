# PRUEBA — 41c OTA y vuelta atrás

## Material
Placa con WiFi y un PC con Python en la misma red.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Crea `include/secretos.h` con `URL_VERSION` apuntando a tu PC y sube la versión 1.0.0 por USB.
2. **ArduinoOTA:** cambia `VERSION` a 1.0.1, descomenta `upload_protocol = espota` y `upload_flags` en `platformio.ini` y sube con `pio run -e <entorno> -t upload --upload-port placa.local`.
3. **HTTP:** cambia `VERSION` a 1.0.2, compila (`pio run -e <entorno>`) y sirve el binario: `python repo/python/rest/esp32_simulado_http.py 8000 .pio/build/<entorno>/firmware.bin 1.0.2`. Reinicia la placa.
4. **Rollback:** compila una versión 1.0.3 con una clave WiFi mala, súbela por HTTP y espera 2 min.

## Debe verse
- Tras cada carga: «versión 1.0.x en app1 (pendiente de verificar)» y, a los 30 s con red, «imagen nueva validada».
- En el paso 4: «la imagen nueva no funciona: vuelta atrás» y la placa arranca de nuevo con la versión anterior.
