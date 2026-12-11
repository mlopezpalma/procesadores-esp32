# Prueba en placa — 51a-lora-punto-a-punto

## Material
- Dos placas de la tabla del capítulo (Heltec V3, T-Beam, LoRa32, DevKit + RFM95W o S3 + SX1262), cada una con su antena de 868 MHz.
- Para las DevKit, el módulo cableado según `conexiones.yaml`.

## Conexiones
| Señal | ESP32 + RFM95W | S3 + SX1262 | Placas con LoRa integrado |
|---|---|---|---|
| SCK / MISO / MOSI / CS | 18 / 19 / 23 / 5 | 12 / 13 / 11 / 10 | de fábrica |
| RESET | 14 | 4 | de fábrica |
| DIO0 (SX1276) o DIO1 (SX1262) | 26 | 5 | de fábrica |
| DIO1 (SX1276) o BUSY (SX1262) | 27 | 6 | de fábrica |

## Pasos
1. Enrosca las antenas **antes** de alimentar.
2. Graba el mismo programa en las dos placas, cada una con su entorno.
3. Abre el monitor serie de una de ellas a 115 200 baudios, con las placas a más de 1 m.
4. Aleja una placa por la casa y después por la calle.

## Debe verse
- `Nodo XXXX en 869.525 MHz, SF9, BW 125 kHz` y, cada 10–20 s, una línea `->` con el tiempo en el aire.
- Líneas `<-` con el texto de la otra placa, su RSSI, su SNR y el error de frecuencia.
- RSSI, SNR y distancia máxima: (pendiente de medir en placa).
