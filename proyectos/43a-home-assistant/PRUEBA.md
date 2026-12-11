# Prueba en placa — 43a-home-assistant

## Material
- Una placa ESP32, S2, S3, C3 o C6, un LED con 330 Ω y un relé (o un segundo LED).
- Home Assistant con la integración MQTT apuntando a tu Mosquitto (capítulo de infraestructura).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| LED regulable (ánodo, 330 Ω a GND) | GPIO26 | GPIO18 | GPIO4 | GPIO4 | GPIO4 |
| IN del relé | GPIO27 | GPIO17 | GPIO5 | GPIO5 | GPIO5 |

## Pasos
1. Crea `include/secretos.h` con el usuario MQTT que use la placa, sube y abre el monitor.
2. En Home Assistant: Ajustes → Dispositivos y servicios → MQTT. Busca «Placa del libro xxxxxx».
3. Cambia el interruptor, enciende la luz, mueve el brillo y cambia el periodo a 5 s.
4. Reinicia Home Assistant.
5. Para borrar el dispositivo: `mosquitto_pub -t homeassistant/device/xxxxxx/config -r -n`.

## Debe verse
- Monitor: `Descubrimiento: … B en homeassistant/device/xxxxxx/config`.
- En Home Assistant, un dispositivo con cuatro entidades: Temperatura, Relé, Luz (con brillo) y Periodo de medida.
- Cada cambio en Home Assistant mueve el relé o el LED y el estado vuelve a Home Assistant.
- Tras reiniciar Home Assistant, el monitor vuelve a imprimir `Descubrimiento:` (mensaje de nacimiento).
- Al desenchufar la placa, las entidades pasan a «No disponible» en 15–23 s.
