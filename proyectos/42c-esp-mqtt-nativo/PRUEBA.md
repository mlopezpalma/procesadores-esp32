# Prueba en placa — 42c-esp-mqtt-nativo

## Material
- Una placa ESP32, S2, S3, C3 o C6.
- Mosquitto en el PC con el listener TLS de `repo/infra/mosquitto/mosquitto.conf`.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna | — | — | — | — | — |

## Pasos
1. Sin TLS: `secretos.h` con `MQTT_URI "mqtt://IP_DEL_PC:1883"`. Sube y abre el monitor.
2. Con TLS: en `repo/infra` ejecuta `./certificados.sh certs IP_DEL_PC placa1`, copia `certs/tls_placa1.h` como `include/tls_placa.h`, pon `MQTT_URI "mqtts://IP_DEL_PC:8883"` y vuelve a subir.
3. TLS mutuo: pon `require_certificate true` y `use_identity_as_username true` en `mosquitto.conf`, reinicia Mosquitto y repite.
4. Para el broker un momento (`systemctl stop mosquitto`) y vuelve a arrancarlo.

## Debe verse
- `Broker mqtts://…, TLS con certificados`, `MQTT: conectado` y cada 10 s `-> {"temp":…} (msg_id N, outbox … B)` seguido de `MQTT: confirmado msg_id=N`.
- Con un certificado de otra CA: `MQTT: error TLS/TCP …` y ninguna conexión.
- Con el broker parado: `desconectado; reintenta solo` y, al volver, la reconexión sin tocar la placa. Los mensajes encolados durante el corte se envían después (pendiente de medir en placa cuántos caben).
- Tiempo del apretón de manos TLS: (pendiente de medir en placa).
