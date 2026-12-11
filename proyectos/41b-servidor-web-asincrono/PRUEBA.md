# PRUEBA — 41b Servidor web asíncrono con LittleFS y WebSocket

## Material
Placa con WiFi, opcional un LED con 330 Ω, y un PC o móvil en la misma red.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| LED (ánodo, con 330 Ω) | GPIO2 | GPIO2 | GPIO2 | GPIO2 | GPIO2 |

## Pasos
1. Crea `include/secretos.h`.
2. Sube las páginas: `pio run -e <entorno> -t uploadfs`; después el programa: `-t upload`.
3. Abre `http://placa.local` en dos navegadores a la vez.
4. En el PC: `python repo/python/rest/cliente_rest.py http://placa.local estado` y `… led 1`.

## Debe verse
- El panel con tiempo, RSSI, temperatura interna y «Navegadores: 2», que se actualiza dos veces por segundo.
- Al pulsar LED en un navegador, el botón cambia en los dos.
- El cliente de Python recibe el mismo JSON y enciende el LED.
