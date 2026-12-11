# Prueba en placa — 56c-cdc-caudal

## Material
- ESP32-S3-DevKitC-1 o una placa S2, dos cables USB de datos.

## Conexiones
| Elemento | Conexión |
|---|---|
| Conector «UART» | PC (grabar y monitor de eventos) |
| Conector «USB» | PC (puerto CDC de TinyUSB) |

## Pasos
1. Graba por «UART» y abre el monitor en ese puerto.
2. Enchufa «USB». Linux: `dmesg | tail` debe decir `cdc_acm … ttyACM`. Windows: un nuevo COM en «Puertos (COM y LPT)». macOS: `/dev/cu.usbmodem…`.
3. Abre el puerto CDC con otro terminal a 9600 baudios y escribe `INFO`.
4. Desde `repo/python`: `python -m usbdisp.caudal_cdc --bytes 1000000`.

## Debe verse
- En el monitor UART: `PC pide 9600 baudios (sin efecto en USB)` y `DTR=1 RTS=…` al abrir el puerto.
- `INFO` contesta `56c baudios=9600 dtr=1`.
- `caudal_cdc` imprime los kB/s de ida y vuelta y `patrón bien` (pendiente de medir en placa).
