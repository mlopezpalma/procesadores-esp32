# Prueba en placa — 42a-sensor-pubsubclient

## Material
- Una placa ESP32, S2, S3, C3 o C6 con cable USB.
- Un PC con Mosquitto (`repo/infra/mosquitto/`) en la misma red WiFi.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna: usa el sensor de temperatura interno | — | — | — | — | — |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y pon tu red y la IP del PC.
2. En el PC: `mosquitto_sub -h localhost -t 'libro/#' -v` (con `-u` y `-P` si el broker pide usuario).
3. Sube el programa y abre el monitor serie a 115200 baudios.
4. Desenchufa la placa y espera unos 22 s (1,5 × keep alive de 15 s).

## Debe verse
- En el monitor: `Placa libro/xxxxxx`, `MQTT: conectado como sensor-xxxxxx` y una línea `-> libro/xxxxxx/temperatura {"temp":…}` cada 10 s.
- En `mosquitto_sub`: `libro/xxxxxx/estado online` y las medidas.
- Tras desenchufar: `libro/xxxxxx/estado offline` entre 15 y 23 s después (pendiente de medir en placa).
- La temperatura es la del silicio, varios grados por encima de la del aire.
