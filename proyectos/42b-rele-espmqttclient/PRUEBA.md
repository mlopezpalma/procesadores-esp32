# Prueba en placa — 42b-rele-espmqttclient

## Material
- Una placa ESP32, S2, S3, C3 o C6.
- Un módulo de relé de 3,3 V con transistor (o un LED con 330 Ω para probar).
- Mosquitto en el PC, en la misma red.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| IN del relé (o ánodo del LED) | GPIO26 | GPIO18 | GPIO4 | GPIO4 | GPIO4 |
| VCC del relé | 3V3 (o 5V si el módulo lo pide y la entrada acepta 3,3 V) | ídem | ídem | ídem | ídem |
| GND | GND | GND | GND | GND | GND |

## Pasos
1. Crea `include/secretos.h` a partir de la plantilla, sube el programa y abre el monitor.
2. En el PC: `mosquitto_sub -t 'libro/+/rele' -t 'libro/+/estado' -v`.
3. Envía `mosquitto_pub -t libro/xxxxxx/rele/set -m ON -q 1` y después `OFF` y `TOGGLE`.
4. Desenchufa la placa, envía `ON` con `-q 1` y vuelve a enchufarla.

## Debe verse
- `MQTT: conectado (sesión nueva)` la primera vez y `(sesión recuperada)` tras reiniciar.
- Con cada orden: el relé conmuta, el monitor imprime `Orden ON (QoS 1, dup 0) -> relé ON` y `mosquitto_sub` muestra `libro/xxxxxx/rele ON`.
- En el paso 4, la orden enviada con la placa apagada se ejecuta al reconectar.
- Una orden desconocida (`hola`) no hace nada.
