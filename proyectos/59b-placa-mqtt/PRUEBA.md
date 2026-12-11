# PRUEBA — 59b Placa para el panel MQTT

## Material
Placa ESP32, S2, S3, C3 o C6; LED con 330 Ω; Mosquitto con listener WebSocket (`infra/base`); PC con navegador.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ánodo del LED (330 Ω en serie) | GPIO18 | GPIO18 | GPIO18 | GPIO7 | GPIO18 |

## Pasos
1. Crea `include/secretos.h` con la WiFi y la IP del broker; sube el programa.
2. `mosquitto_sub -t 'libro/#' -v` en el PC.
3. Desde `repo/web`: `python -m http.server`; abre `http://localhost:8000/panel-mqtt/` y conecta a `ws://<broker>:9001`.
4. Pulsa «Relé ON» y «Relé OFF». Después, desenchufa la placa.

## Debe verse
- `libro/xxxxxx/estado online`, `…/info {"ip":…}` y una temperatura cada 10 s en `mosquitto_sub`.
- Una tarjeta con la temperatura, la gráfica y «hace N s» que vuelve a 0 con cada medida.
- El LED obedece y la tarjeta dice «relé encendido» o «apagado».
- Unos 22 s después de desenchufar (1,5 × keep alive de 15 s), la tarjeta se atenúa: el broker publicó el last will `offline`.
