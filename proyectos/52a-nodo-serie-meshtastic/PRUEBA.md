# Prueba en placa — 52a-nodo-serie-meshtastic

## Material
- Un ESP32 cualquiera (ESP32, S3, C3, C6 o H2), un NTC de 10 kΩ (B = 3950 K) y una resistencia de 10 kΩ.
- Una T-Beam con Meshtastic 2.7.26 en EU_868 y otro nodo con la aplicación del móvil.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 | H2 | T-Beam |
|---|---|---|---|---|---|---|
| TX → RXD del nodo | GPIO25 | GPIO17 | GPIO4 | GPIO6 | GPIO10 | GPIO35 |
| RX ← TXD del nodo | GPIO26 | GPIO18 | GPIO5 | GPIO7 | GPIO11 | GPIO15 |
| Divisor del NTC | GPIO34 | GPIO1 | GPIO3 | GPIO3 | GPIO2 | — |
| GND | GND | GND | GND | GND | GND | GND |

## Pasos
1. En la T-Beam: `meshtastic --set serial.enabled true --set serial.mode TEXTMSG --set serial.rxd 35 --set serial.txd 15 --set serial.baud BAUD_38400`.
2. Graba el 52a y abre su monitor serie.
3. Desde el móvil, escribe «?temp» en el canal primario.

## Debe verse
- A los 10 s, `-> malla: T=... C n=0` en el monitor y el mismo texto en el móvil, como mensaje del nodo T-Beam.
- Al escribir «?temp», `<- XXXX dice «?temp»` y una respuesta inmediata.
- Temperatura medida frente a un termómetro de referencia y tiempo de entrega: (pendiente de medir en placa).
