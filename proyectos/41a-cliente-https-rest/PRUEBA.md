# PRUEBA — 41a Cliente HTTPS y REST

## Material
Placa con WiFi y salida a Internet; un PC con Python en la misma red.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. En el PC: `python repo/python/rest/esp32_simulado_http.py 8000` y anota su IP.
2. Crea `include/secretos.h` con tu red y `URL_PC = "http://<IP del PC>:8000/api/medidas"`.
3. Sube el programa y abre el monitor.
4. En el PC: `python repo/python/rest/cliente_rest.py http://localhost:8000 medidas`.

## Debe verse
- Cada minuto: `21,4 °C  63 %  (… ms con TLS)` (los valores de Open-Meteo para Barcelona) y `POST al PC: 201 {"ok": true, "n": 1}`.
- En el PC, las medidas guardadas.
- Si cambias la raíz por otra (por ejemplo ISRG Root X2 sola), el GET debe fallar con un error de TLS: anótalo.
