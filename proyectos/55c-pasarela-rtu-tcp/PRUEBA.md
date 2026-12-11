# PRUEBA — 55c-pasarela-rtu-tcp

## Material
- Una WT32-ETH01 (o una Olimex ESP32-POE), un MAX3485, 120 Ω y dos de 390 Ω.
- Uno o más esclavos a 19 200 8E1: el ESP32 del 54b (dirección 10) y, si lo tienes, un SDM120 configurado a 19 200 8E1.
- Un PC con Python y `pymodbus==3.16.2`.

## Conexiones
| Señal | WT32-ETH01 | ESP32-POE |
|---|---|---|
| RO (RX) | 5 | 36 |
| DI (TX) | 17 | 4 |
| DE y /RE | 33 | 33 |

## Pasos
1. Graba y anota la IP.
2. Desde `repo/python`: `python -m modbus.cliente --tcp <IP>:502 esp32 10` y, en otra terminal a la vez, `… sdm120 1`.
3. Pide una unidad que no existe: `python -m modbus.cliente --tcp <IP>:502 esp32 33`.

## Debe verse
- Las dos tablas en el PC, sin errores, aunque las dos peticiones vayan a la vez.
- Con la unidad 33: `ERROR: … exception_code=11` (0x0B) tras ≈ 300 ms.
- Cada 30 s en el monitor: `Atendidas N, sin respuesta M`.
