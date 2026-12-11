# Prueba en placa — 71f-ordenes-mqtt

## Material
- Una placa con WiFi (ESP32, S2, S3, C3 o C6), un LED con una resistencia de 330 Ω y un módulo de relé que se active con 3,3 V.
- Un PC con Mosquitto y la pasarela arrancada con `--mqtt IP:1883` (o la API simulada para probar sin clave).

## Conexiones
| Elemento | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| LED (por 330 Ω, cátodo a GND) | GPIO23 | GPIO9 | GPIO9 | GPIO10 | GPIO10 |
| Relé IN | GPIO19 | GPIO10 | GPIO10 | GPIO4 | GPIO11 |
| Relé VCC / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND |

## Pasos
1. Rellena `include/secretos.h` (WiFi, broker y `PLACA "salon"`), graba y abre el monitor.
2. `mosquitto_sub -t 'libro/#' -v` en el PC.
3. A mano: `mosquitto_pub -t libro/salon/llm/orden -m '{"orden":"luz","valor":40,"id":1}'`.
4. Repite el mismo mensaje; después `{"orden":"luz","valor":400,"id":2}` y `{"orden":"abrir","valor":1,"id":3}`.
5. Con la pasarela: `curl -H "Authorization: Bearer cambia-esto-1" -d '{"texto":"enciende el relé del salón"}' http://IP:8080/v1/orden`.

## Debe verse
- `Aplicada: …`, el LED a media luz y el estado retenido `{"luz":40,"rele":0,"temp":…}`.
- `Rechazada (orden repetida)`, `Rechazada (fuera de rango)` y `Rechazada (orden no permitida)`, sin cambios en el LED.
- Con la pasarela, el relé conmuta y la respuesta JSON lista la acción enviada.
