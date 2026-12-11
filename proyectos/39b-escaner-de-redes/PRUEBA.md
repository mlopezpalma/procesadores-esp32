# PRUEBA — 39b Escáner de redes

## Material
Una placa ESP32, S2, S3, C3 o C6 y cable USB. No hace falta red propia.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. `pio run -e <entorno> -t upload` y abre el monitor a 115200 baudios.
2. Compara la lista con la que da el móvil o el PC (`nmcli dev wifi` en Linux, `netsh wlan show networks mode=bssid` en Windows).

## Debe verse
- Cada 15 s, «Escaneando...», el tiempo del escaneo (unos segundos) y una tabla con número, canal, RSSI, seguridad y SSID.
- La tabla de interferencia por canal (dBm equivalentes) y «Canal recomendado entre 1, 6 y 11».
- Las redes del móvil aparecen con un RSSI parecido (±5 dB).
