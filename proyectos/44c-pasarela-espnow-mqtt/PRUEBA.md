# Prueba en placa — 44c-pasarela-espnow-mqtt

## Material
- Una placa con WiFi como pasarela (alimentada siempre por USB) y uno o varios sensores 44d.
- Router WiFi y Mosquitto en el PC.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna | — | — | — | — | — |

## Pasos
1. Crea `include/secretos.h` con la red y el broker. Sube y abre el monitor.
2. Copia la MAC que imprime en el `secretos.h` del sensor 44d.
3. En el PC: `mosquitto_sub -t 'libro/espnow/#' -v`.
4. Cambia el canal del router (por ejemplo, del 1 al 11) y reinicia el router.

## Debe verse
- `Pasarela, MAC de estación xx:xx:…` y `ESP-NOW en el canal N del router: OK`.
- Por cada despertar de un sensor, una línea `libro/espnow/<mac>/medida {"temp":…,"n":…,"rssi":…}` en el monitor y en `mosquitto_sub`.
- Paso 4: la pasarela vuelve a conectar en el canal nuevo; el sensor falla una vez en el canal guardado, busca y encuentra el nuevo (su primer envío tarda más).
