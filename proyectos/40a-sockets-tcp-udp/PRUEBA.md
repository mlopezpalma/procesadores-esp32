# PRUEBA — 40a Sockets TCP y UDP

## Material
Placa con WiFi, un PC con Python 3 en la misma red (Linux, Windows o macOS) y, opcional, un LED con resistencia de 330 Ω.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| LED (ánodo, con 330 Ω) | GPIO2 | GPIO2 | GPIO2 | GPIO2 | GPIO2 |

## Pasos
1. Crea `include/secretos.h`, sube el programa y anota la IP del monitor.
2. En el PC, en `repo/python/wifi/`: `python sockets_esp32.py descubrir`.
3. `python sockets_esp32.py orden <IP> HOLA`, después `LED 1`, `ESTADO` y `LED 0`.
4. `python sockets_esp32.py quien`.
5. En Windows, si no llega nada, permite Python en el cortafuegos para redes privadas.

## Debe verse
- `descubrir`: `placa-XXXX  <IP>:3333`.
- `HOLA placa-XXXX`, `OK LED 1` (el LED se enciende), `t_ms=… rssi=… led=1`, `OK LED 0`.
- `quien`: `AQUI placa-XXXX <IP>`. Si el router filtra el multicast, no llega nada: anótalo.
