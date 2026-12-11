# PRUEBA — 54b-esclavo-sensores

## Material
- Una placa ESP32 (o cualquiera de las seis), un MAX3485, un módulo de 2 relés de 3,3 V, un pulsador y un potenciómetro de 10 kΩ.
- Un adaptador USB-RS-485 en el PC y Python con `pymodbus==3.16.2` y `pyserial`.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| RO, DI, DE | 26, 27, 25 | 18, 17, 16 | 4, 5, 6 | 4, 5, 6 | 6, 7, 3 | 10, 11, 12 |
| Relé 1, relé 2 | 32, 33 | 33, 34 | 15, 16 | 10, 1 | 18, 19 | 4, 5 |
| Pulsador (a GND) | 4 | 35 | 17 | 0 | 20 | 0 |
| Cursor del potenciómetro | 34 | 1 | 1 | 3 | 1 | 1 |

## Pasos
1. Graba y abre el monitor.
2. Desde `repo/python`: `python -m modbus.cliente --serie /dev/ttyUSB0 --baudios 19200 esp32 10` (en Windows, `COM5`).
3. `… esp32 10 --rele1 1` y luego `--rele1 0`; `… --periodo 50` y `--periodo 500`.
4. Mueve el potenciómetro y pulsa el pulsador entre lecturas.

## Debe verse
- La tabla con `segundos_encendido`, `tension_adc`, `peticiones` que crece, `temperatura`, `periodo_ms` y `umbral_mv`.
- El relé 1 conmuta. Con `--periodo 50`: `ERROR: … exception_code=3` y el periodo no cambia.
- `pulsador 1` mientras está pulsado; `tension_adc` entre 0 y ≈ 3100 mV.
