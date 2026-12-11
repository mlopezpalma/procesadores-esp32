# Prueba en placa — 57b-telemetria-wifi

## Material
- Una placa con WiFi (ESP32, S2, S3, C3 o C6) y Mosquitto en el PC, en la misma red.

## Conexiones
| Elemento | Conexión |
|---|---|
| USB | PC (solo alimentación y monitor) |

## Pasos
1. Crea `include/secretos.h` desde la plantilla, graba y anota el id de la placa del monitor (`57b: placa a1b2c3`).
2. `mosquitto_sub -t 'esp32pc/#' -v`.
3. Desde `repo/python`: `python -m esp32pc escuchar mqtt://IP_DEL_BROKER/a1b2c3 --segundos 10`.
4. `python -m esp32pc orden mqtt://IP_DEL_BROKER/a1b2c3 "led 1"`.
5. `python -m esp32pc escuchar udp://:4210 --segundos 5` y `python -m esp32pc escuchar http://IP_DE_LA_PLACA --segundos 5`.
6. Desenchufa la placa con `mosquitto_sub` abierto.

## Debe verse
- `esp32pc/a1b2c3/estado online` y una medida JSON por segundo.
- `ok led 1` como respuesta; el LED RGB en azul donde exista.
- Las mismas medidas por UDP (si el cortafuegos del PC deja pasar el puerto 4210) y por HTTP.
- Unos 22 s después de desenchufar (1,5 × 15 s de keepalive), `esp32pc/a1b2c3/estado offline`.
