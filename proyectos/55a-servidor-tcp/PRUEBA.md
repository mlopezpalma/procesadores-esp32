# PRUEBA — 55a-servidor-tcp

## Material
- Una WT32-ETH01 con cable de red, o un ESP32, S3, C3 o C6 con WiFi.
- Un PC en la misma red con Python y `pymodbus==3.16.2`.

## Conexiones
| Placa | Entorno | Red |
|---|---|---|
| WT32-ETH01 | `wt32eth01` | cable |
| ESP32, S3, C3, C6 | `esp32`, `esp32s3`, `esp32c3`, `esp32c6` | WiFi (`include/secretos.h`) |

## Pasos
1. Graba y anota la IP.
2. Desde `repo/python`: `python -m modbus.cliente --tcp <IP>:502 esp32 1 --rele1 1`.
3. Repite con la unidad 255: `… esp32 255`.

## Debe verse
- `Servidor Modbus TCP en 192.168.…:502 por cable` (o `WiFi`).
- En el PC, la tabla del mapa, con `rele1 1` y `pulsador 1` (la entrada copia la bobina 0 en este proyecto).
- Con la unidad 7 (no registrada): `ERROR: …`, sea por una excepción o por falta de respuesta; anota cuál da eModbus (pendiente de comprobar en placa).
