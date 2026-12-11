# Prueba en placa — 43c-ota-mqtt

## Material
- Una placa ESP32, S2, S3, C3 o C6 con 4 MB de flash (la tabla de particiones predeterminada tiene dos ranuras OTA).
- Mosquitto y Python en el PC.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna | — | — | — | — | — |

## Pasos
1. Crea `include/secretos.h`, sube el programa (build 11) por USB y abre el monitor.
2. Cambia `FW_BUILD` a 12, compila sin subir (`pio run -e <entorno>`) y sirve el binario: `cd .pio/build/<entorno> && python -m http.server 8000`.
3. Publica la orden: `mosquitto_pub -t libro/xxxxxx/ota/set -q 1 -m '{"build":12,"url":"http://IP_DEL_PC:8000/firmware.bin"}'` y mira `mosquitto_sub -t 'libro/+/ota/#' -v`.
4. Repite la orden con `"build":11`.
5. Prueba la vuelta atrás: compila un build 13 con un `MQTT_HOST` que no existe, publica la orden y espera 60 s.

## Debe verse
- Paso 3: `{"fase":"descargando","pct":0}`, …, `"pct":100`, `"reiniciando"`; la placa arranca con `Build 12 (a prueba)` y después `OTA: imagen validada`.
- Paso 4: `OTA: build 11 ignorado (tengo 12)`.
- Paso 5: `Build 13 (a prueba)`, a los 60 s `vuelvo a la anterior` y la placa arranca otra vez con el build 12.
- Tiempo de descarga de un binario de unos 1 MB: (pendiente de medir en placa).
