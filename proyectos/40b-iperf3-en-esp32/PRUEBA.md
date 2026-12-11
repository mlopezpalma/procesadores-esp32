# PRUEBA — 40b Caudal con iperf3

## Material
Placa con WiFi, router y un PC con iperf3 (Linux: `sudo apt install iperf3`; macOS: `brew install iperf3`; Windows: el binario de iperf3 enlazado desde la página oficial, iperf.fr, descomprimido en una carpeta del PATH).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Crea `include/secretos.h`, sube el programa y anota la IP.
2. Con el PC por cable al router: `iperf3 -c <IP> -t 10` y después `iperf3 -c <IP> -t 10 -R`.
3. O con el programa del libro: `python repo/python/wifi/caudal.py <IP>` y `… --inverso`.
4. Repite a 1 m, a 5 m y tras una pared, y anota el RSSI del monitor.

## Debe verse
- En el PC, el informe de iperf3 con «sender» y «receiver» en Mbit/s.
- En el monitor: `PC->ESP32: … Mbit/s` y `ESP32->PC: … Mbit/s`.
- Cifras del orden de los límites del capítulo (ventana TCP), pendientes de medir en placa.
