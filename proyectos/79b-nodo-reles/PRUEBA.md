# Prueba en placa — 79b-nodo-reles

## Material
- ESP32 DevKitC (o S3, C3, C6) y un módulo de 2 relés con optoacoplador y puente JD-VCC (entradas activas a nivel bajo).
- Red WiFi y Mosquitto; Home Assistant con la integración MQTT para el paso 5 (opcional).

## Conexiones
| Módulo de relés | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| IN1 | GPIO26 | GPIO4 | GPIO4 | GPIO18 |
| IN2 | GPIO27 | GPIO5 | GPIO5 | GPIO19 |
| VCC (optos) | 3V3 | 3V3 | 3V3 | 3V3 |
| JD-VCC (bobinas, sin puente) | 5V | 5V | 5V | 5V |
| GND | GND | GND | GND | GND |

Quita el puente VCC–JD-VCC del módulo. Ningún relé conmuta tensión de red en esta prueba.

## Pasos
1. Copia `secretos.ejemplo.h` como `secretos.h`, rellena red y broker y sube.
2. Al arrancar no debe oírse ningún clic de relé.
3. `mosquitto_sub -v -t 'casa/nodo-reles/#'`: aparecen `disponible online`, `r1/estado OFF` y `r2/estado OFF`.
4. `mosquitto_pub -t casa/nodo-reles/r1/set -m ON`: clic, LED del módulo y `r1/estado ON`.
5. En Home Assistant aparece el dispositivo «Nodo de relés» con dos interruptores.
6. Quita la alimentación: a los pocos segundos (keep alive) el broker publica `disponible offline`. Al volver, cada relé recupera su estado anterior.

## Debe verse
- Los estados retenidos coinciden siempre con lo que hacen los relés.
- Una carga distinta de ON u OFF se ignora.
