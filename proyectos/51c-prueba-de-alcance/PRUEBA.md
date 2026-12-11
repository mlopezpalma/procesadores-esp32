# Prueba en placa — 51c-prueba-de-alcance

## Material
- Una placa con el 51a como baliza fija, en alto y con su posición anotada.
- Una T-Beam (GPS integrado) con un módulo microSD, o una LoRa32 (microSD integrada) con un GPS NEO-6M/M8N.
- Tarjeta microSD en FAT32 y una batería para la placa móvil.

## Conexiones
| Señal | T-Beam | LoRa32 V2.1 | Heltec V3 |
|---|---|---|---|
| GPS TX → ESP32 RX | integrado (GPIO34) | GPIO34 | GPIO47 |
| GPS RX ← ESP32 TX | integrado (GPIO12) | GPIO4 | GPIO48 |
| SD SCK / MISO / MOSI / CS | 14 / 2 / 13 / 25 | integrada (14 / 2 / 15 / 13) | 5 / 6 / 4 / 7 |

## Pasos
1. Pon en marcha la baliza 51a.
2. Graba el 51c, espera al aire libre a que el GPS tenga posición y sal a caminar alejándote de la baliza.
3. Al volver, copia `ALCANCE.CSV` al PC y ejecuta `python -m lora.alcance ALCANCE.CSV --base LAT,LON`.

## Debe verse
- En el monitor, una línea por trama recibida, con `con posición` cuando el GPS tiene fijo.
- En el PC, el número de tramas recibidas y perdidas, la distancia máxima, el exponente n ajustado, `alcance.html` y `alcance.png`.
- Distancia máxima y exponente n de tu terreno: (pendiente de medir en placa).
