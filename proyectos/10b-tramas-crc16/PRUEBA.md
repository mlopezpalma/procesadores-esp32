# Prueba en placa — 10b-tramas-crc16

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2 y su cable USB.
- Un cable dupont hembra-hembra.

## Conexiones
| Puente | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX1 → RX1 | GPIO27 → GPIO26 | GPIO17 → GPIO18 | GPIO5 → GPIO4 | GPIO5 → GPIO4 | GPIO7 → GPIO6 | GPIO11 → GPIO10 |

## Pasos
1. Pon el puente TX1 → RX1.
2. `pio run -e <entorno> -t upload -t monitor`.
3. Observa al menos diez tramas.
4. Quita el puente durante unos segundos y vuelve a ponerlo.

## Debe verse
```
CRC de "123456789": 0x29B1 (debe ser 0x29B1)
sec   0 OK   enviadas 2  reintentos 1  CRC malos 1  perdidas 0
sec   1 OK   enviadas 3  reintentos 1  CRC malos 1  perdidas 0
```
- Cada secuencia múltiplo de 5 necesita un reintento y suma un «CRC malo».
- Sin puente: `NO`, tres envíos por secuencia y el contador `perdidas` sube.
