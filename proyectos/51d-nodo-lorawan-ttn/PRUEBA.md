# Prueba en placa — 51d-nodo-lorawan-ttn

## Material
- Una placa con LoRa (Heltec V3, T-Beam, LoRa32 o DevKit + RFM95W) con antena.
- Una cuenta en The Things Network y cobertura de una pasarela (mapa de TTN) o una pasarela propia de 8 canales.

## Conexiones
| Señal | Igual que el 51a |
|---|---|
| Radio LoRa | `radio_placa.h` (en el SX1276, DIO0 y DIO1 conectados) |

## Pasos
1. Registra el dispositivo en TTN (LoRaWAN 1.0.4, plan europeo con RX2 a SF9, *Resets join nonces*).
2. Copia DevEUI, AppKey y NwkKey a `include/secretos.h` y graba.
3. Pega `web/lora/decodificador_ttn.js` como decodificador de subida.
4. En el PC: `python -m lora.ttn --usuario tuapp@ttn --clave NNSXS...`.

## Debe verse
- `Unido. DevAddr ...` y una subida cada 10 min con el aire acumulado del día.
- En *Live data* de TTN, `temperatura_c`, `bateria_v` y `contador`, con el RSSI, la SNR y el SF de cada pasarela.
- En el PC, una línea por subida.
- Tiempo hasta la unión y SF asignado por el ADR: (pendiente de medir en placa).
