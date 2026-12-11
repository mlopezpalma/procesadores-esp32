# Prueba en placa — 51e-pasarela-un-canal

## Material
- Una placa con LoRa y WiFi (Heltec V3, T-Beam, LoRa32 o DevKit con módulo).
- Al menos un nodo con el 51a o el 51b.
- Un broker MQTT en la red (Mosquitto).

## Conexiones
| Señal | Igual que el 51a |
|---|---|
| Radio LoRa | `radio_placa.h` |

## Pasos
1. Rellena `include/secretos.h` con la WiFi y el broker, y graba.
2. En el PC: `mosquitto_sub -h IP_DEL_BROKER -t 'libro/lora/#' -v`.
3. Enciende el nodo 51a.

## Debe verse
- `libro/lora/XXXXXX/estado online` al conectar.
- Un JSON por trama del 51a con `texto`, `rssi`, `snr`, `df_hz`, `sf` y `frecuencia`.
- Con el 51b, el campo `texto` lleva bytes cifrados escapados: la pasarela no tiene la clave.
- Tramas perdidas con varios nodos a la vez: (pendiente de medir en placa).
