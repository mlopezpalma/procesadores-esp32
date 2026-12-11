# Prueba en placa — 43e-nube-tls-mutuo

## Material
- Una placa ESP32, S2, S3, C3 o C6 con WiFi con salida a Internet.
- Una cuenta de AWS (o un broker propio con `require_certificate true`).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna | — | — | — | — | — |

## Pasos
1. En AWS IoT Core: crea el «thing» `sensor1`, descarga su certificado, su clave y Amazon Root CA 1, y asócialo a una política que permita `iot:Connect` con el cliente `sensor1` y `iot:Publish` en `libro/sensor1/*`.
2. Pega los tres PEM y el endpoint en `include/secretos.h`. Sube y abre el monitor.
3. En la consola de AWS, «Cliente de prueba MQTT», suscríbete a `libro/#`.
4. Prueba también con el broker propio: `NUBE_HOST` = IP del PC, puerto 8883 y los PEM de `certificados.sh`.

## Debe verse
- `Conexión TLS+MQTT: OK en … ms` (pendiente de medir en placa el tiempo del apretón de manos).
- Una medida por minuto en el cliente de prueba.
- Con la política equivocada, AWS cierra la conexión: `fallo` sin texto de error TLS (el TLS fue bien; lo rechaza la política).
- Sin hora (NTP bloqueado), la placa no intenta conectar.
