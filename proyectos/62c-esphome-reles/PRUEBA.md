# PRUEBA — 62c Relés y persiana con ESPHome

## Material
ESP32 DevKitC; módulo de 4 relés de 5 V con optoacoplador; para la persiana, un motor tubular con final de carrera (o dos LED para probar).

## Conexiones
| Entrada del módulo | ESP32 |
|---|---|
| VCC | 5V |
| GND | GND |
| IN1 (luz) | GPIO25 |
| IN2 (enchufe) | GPIO26 |
| IN3 (subir) | GPIO27 |
| IN4 (bajar) | GPIO33 |

## Pasos
1. En `repo/esphome`, copia `secrets.ejemplo.yaml` como `secrets.yaml`, pon tu WiFi y genera una clave con `openssl rand -base64 32` para esta placa.
2. `esphome run reles-salon.yaml` con la placa por USB (la primera vez); después, por la red.
3. En Home Assistant: Ajustes → Dispositivos y servicios; la placa aparece descubierta. Pega la misma clave.

## Debe verse
- En Home Assistant: Luz, Enchufe y Persiana (con abrir, cerrar, parar y posición).
- Pide «abrir» y, durante el recorrido, «cerrar»: el relé de subir se suelta, pasan 500 ms y entra el de bajar. Nunca suenan los dos a la vez.
- Tras cortar la luz, la Luz vuelve como estaba y el Enchufe arranca apagado.
