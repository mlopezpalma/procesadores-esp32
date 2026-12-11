# PRUEBA — 49a-cli

## Material
- Una placa ESP32-C6 o ESP32-H2 (mejor dos, para formar una red a mano).

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| USB | conector USB (USB-Serial-JTAG) | conector USB |

## Pasos
1. `pio run -e esp32c6 -t upload -t monitor` (o `-e esp32h2`).
2. En la primera placa: `dataset init new`, `dataset networkkey 00112233445566778899aabbccddeeff`, `dataset channel 15`, `dataset commit active`, `ifconfig up`, `thread start`; espera 10 s y `state`.
3. `dataset active -x` copia el dataset en hexadecimal; en la segunda placa: `dataset set active <hex>`, `ifconfig up`, `thread start`.
4. En las dos: `state`, `rloc16`, `ipaddr`, `ping <ML-EID de la otra>`.

## Debe verse
- `state` = `leader` en la primera y `child` y luego `router` en la segunda (tarda hasta unos 2 min en subir a router).
- `ping` responde con tiempos del orden de decenas de ms (pendiente de medir en placa).
