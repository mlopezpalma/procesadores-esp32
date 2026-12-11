# PRUEBA — 62a API propia para Home Assistant

## Material
Placa ESP32, S2, S3, C3 o C6; módulo de relé de 5 V con optoacoplador (o un LED con 330 Ω); pulsador; PC con Python y, si lo tienes, Home Assistant en la misma red.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| IN del relé | GPIO27 | GPIO5 | GPIO5 | GPIO5 | GPIO5 |
| Pulsador (a GND) | GPIO4 | GPIO4 | GPIO4 | GPIO4 | GPIO4 |
| VCC del relé | 5V | 5V | 5V | 5V | 5V |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `secretos.h` con tu WiFi y una ficha propia.
2. `pio run -e <entorno> -t upload -t monitor`.
3. En el PC: `curl -H "Authorization: Bearer <ficha>" http://placa-api.local/api/estado`.
4. `curl -X POST -H "Authorization: Bearer <ficha>" -d '{"estado":"TOGGLE"}' http://placa-api.local/api/rele`.
5. En `repo/python`: `python -m ha.placa_ws --placa placa-api.local --ficha <ficha>` y pulsa el pulsador.
6. En Home Assistant, copia `homeassistant/paquetes/placa_rest.yaml` y reinicia.

## Debe verse
- En el monitor, una línea JSON al arrancar, en cada cambio y cada 30 s.
- `curl` sin ficha: `401`. Con ficha: el JSON con `"rele":false` y la temperatura interna.
- El relé suena al conmutar, desde `curl`, desde el pulsador y desde Home Assistant.
- `ha.placa_ws` imprime cada pulsación en menos de un segundo (pendiente de medir en placa).
- En Home Assistant, `switch.placa_api_rele` y `sensor.placa_api_temperatura_interna`.
