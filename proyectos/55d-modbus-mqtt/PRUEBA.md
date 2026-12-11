# PRUEBA — 55d-modbus-mqtt

## Material
- Una WT32-ETH01 (o ESP32-POE), el montaje RS-485 del 55c y un SDM120 de fábrica (2400 8N1, dirección 1).
- Un broker MQTT en la red y Home Assistant con la integración MQTT (opcional).

## Conexiones
Las del 55c: RO 5, DI 17, DE 33 en la WT32-ETH01; RO 36, DI 4, DE 33 en la ESP32-POE.

## Pasos
1. Copia `include/secretos.ejemplo.h` como `secretos.h` con tu broker.
2. `mosquitto_sub -h <broker> -t 'libro/sdm120/#' -t 'homeassistant/sensor/#' -v`.
3. Graba y mira Home Assistant: Ajustes → Dispositivos → MQTT.

## Debe verse
- Cinco mensajes retenidos de configuración en `homeassistant/sensor/sdm120_…/config`.
- Cada 10 s: `{"tension":230.…,"corriente":…,"potencia":…,"frecuencia":50.…,"energia":…}`.
- En Home Assistant, un dispositivo «SDM120 sdm120_…» con cinco entidades; la energía sirve para el panel de energía.
- Sin medidor: `SDM120 sin respuesta` y no se publica nada.
