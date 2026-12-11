# PRUEBA — 39a Conexión WiFi robusta

## Material
Una placa ESP32, S2, S3, C3 o C6 (el H2 no tiene WiFi), cable USB y un router de 2,4 GHz que puedas apagar y encender.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y pon tu red.
2. `pio run -e esp32 -t upload` (o tu entorno) y `pio device monitor -b 115200`.
3. Espera a ver la IP y la hora. Desde el PC: `ping placa.local`.
4. Apaga el router 2 minutos y vuelve a encenderlo. Anota los mensajes.
5. Repite con `USAR_IP_FIJA = true` y comprueba que la IP es la fija.

## Debe verse
- `PARADO -> CONECTANDO`, `CONECTANDO -> CONECTADO`, la IP, el canal, el RSSI y el modo (`bgn`, o `bgnax` en el C6 con un router WiFi 6).
- `mDNS: placa.local` y, cada 10 s, la fecha y la hora de Madrid con `CET` o `CEST`.
- Con el router apagado: `CONECTADO -> ESPERANDO (motivo …)` y esperas de unos 0,5, 1, 2, 4… s que se paran en unos 60 s.
- Al volver el router, reconecta y la espera vuelve a 500 ms.
