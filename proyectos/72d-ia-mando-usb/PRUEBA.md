# Prueba en placa — 72d-ia-mando-usb

## Material
- ESP32-S3 DevKitC-1, una palanca analógica de dos ejes (3,3 V) y cuatro pulsadores.

## Conexiones
| Elemento | ESP32-S3 |
|---|---|
| Palanca VRX / VRY | GPIO1 / GPIO2 |
| Botones 1 a 4 (a GND) | GPIO4, GPIO5, GPIO6, GPIO7 |
| Palanca VCC / GND | 3V3 / GND |
| Conector «USB» (OTG) | PC |
| Conector «UART» | PC (grabar y monitor) |

## Pasos
1. Graba por el conector UART y conecta también el conector USB al PC.
2. Linux: `jstest /dev/input/js0`; Windows: `joy.cpl`.
3. Mueve la palanca y pulsa los botones.
4. Abre el puerto CDC (`/dev/ttyACM0` o el COM nuevo) y escribe `ESTADO`; prueba a escribir `EST`, espera dos segundos y termina `ADO`.

## Debe verse
- Dos ejes que van de −127 a 127 con el centro quieto en 0, y los botones 1 a 4.
- `x=… y=… botones=..` en el terminal, también con la orden escrita a trozos, sin que el mando se congele.
