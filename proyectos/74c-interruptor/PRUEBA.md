# Prueba en placa — 74c-interruptor

## Material
- ESP32-H2 (o C6), pulsador, resistencia de 100 kΩ y condensador de 100 nF; celda LiPo y regulador de 3,3 V.
- La luz 74b ya unida a la red.

## Conexiones
| Señal | H2 | C6 |
|---|---|---|
| Pulsador (a GND; pull-up de 100 kΩ, 100 nF a GND) | 12 | 2 |

## Pasos
1. Borra la flash y sube el programa. Al arrancar se queda 3 min despierto (modo enlace).
2. En ese tiempo, `python -m domotica.instalar` lo nombra `dormitorio/interruptor` y lo enlaza con la luz.
3. Espera a que duerma y pulsa: la luz cambia.
4. Para el servidor (`docker compose stop zigbee2mqtt`) y vuelve a pulsar.
5. Apunta el `En la red en … ms` y el `Toggle … en … ms` de varias pulsaciones (pendiente de medir en placa).

## Debe verse
- `Toggle confirmado` y la luz que cambia en cada pulsación.
- Con Zigbee2MQTT parado, la luz **sigue obedeciendo**: el enlace es directo.
- Una pulsación de 3 s deja el interruptor otra vez 3 min despierto.
