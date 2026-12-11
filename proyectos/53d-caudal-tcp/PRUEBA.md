# PRUEBA — 53d-caudal-tcp

## Material
- Una placa con Ethernet del 53a, cable de red y un PC en el mismo conmutador con `iperf3` instalado.

## Conexiones
| Placa | Entorno |
|---|---|
| WT32-ETH01 | `wt32eth01` |
| ESP32-POE | `esp32poe` |
| T-ETH-Lite | `tethlite` |

## Pasos
1. Graba y anota la IP que imprime.
2. En el PC: `iperf3 -c <IP> -t 10` y luego `iperf3 -c <IP> -t 10 -R`.
3. Repite con la otra placa (RMII frente a W5500).

## Debe verse
- En el PC, el informe de iperf3; en el monitor, `PC->ESP32: … Mbit/s` y `ESP32->PC: … Mbit/s`.
- Valores pendientes de medir en placa: deben quedar por debajo de los techos calculados en el capítulo (≈ 94,9 Mbit/s RMII y ≈ 18,4 Mbit/s el W5500 a 20 MHz).
