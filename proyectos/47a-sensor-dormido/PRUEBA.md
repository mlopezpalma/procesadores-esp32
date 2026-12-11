# Prueba en placa — 47a-sensor-dormido

## Material
- Un ESP32-C6 o ESP32-H2 y un módulo AHT20.
- Un coordinador en marcha con la red abierta: el 47e, el 48a o Zigbee2MQTT con un adaptador USB.
- Para medir el consumo: un amperímetro o un medidor de corriente en serie con la alimentación.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| SDA del AHT20 | GPIO10 | GPIO10 |
| SCL del AHT20 | GPIO11 | GPIO11 |
| VIN del AHT20 | 3V3 | 3V3 |
| GND | GND | GND |

## Pasos
1. Abre la red en el coordinador y sube el programa con `pio run -e esp32c6 -t upload` (o `esp32h2`).
2. Abre el monitor serie. Si la placa estuvo antes en otra red, mantén BOOT pulsado al despertar para el reinicio de fábrica.
3. Comprueba en el coordinador que llegan la temperatura y la humedad.
4. Mide la corriente despierto y dormido, y el tiempo despierto, con el amperímetro (pendiente de medir en placa).

## Debe verse
- `T = 22.41 °C, HR = 47.3 %, confirmado` y `Despierto … ms (despertar 1); a dormir 300 s`.
- Cinco minutos después, otra medida con el contador de despertares aumentado.
- Sin coordinador: `Despierto 10… ms` y vuelve a dormir sin colgarse.
