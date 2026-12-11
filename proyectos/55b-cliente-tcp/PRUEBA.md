# PRUEBA — 55b-cliente-tcp

## Material
- Una WT32-ETH01 o una placa con WiFi.
- Un servidor Modbus TCP: el esclavo simulado del PC, la pasarela 55c con un SDM120 o un medidor con Modbus TCP.

## Conexiones
| Placa | Entorno |
|---|---|
| WT32-ETH01 | `wt32eth01` |
| ESP32, S3, C3, C6 | `esp32`, `esp32s3`, `esp32c3`, `esp32c6` |

## Pasos
1. En el PC, desde `repo/python`: `python -m modbus.esclavo_simulado --tcp 5020 --anfitrion 0.0.0.0` (abre el puerto 5020 en el cortafuegos).
2. En `include/secretos.h`: la IP del PC, puerto 5020 y unidad 1.
3. Graba y abre el monitor. Para el simulador y vuelve a lanzarlo.

## Debe verse
- Cada 2 s: `230,500 V  1,250 A  276,000 W` (los valores del simulador).
- Cada 20 s: `[enviadas …, recibidas …]` con las dos cifras iguales.
- Con el simulador parado: errores `E0 Timeout` o de conexión, y vuelve a leer al arrancarlo.
