# PRUEBA — 46c-balizas

## Material
- Placa con BLE; móvil con nRF Connect o «Beacon Scanner».

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | solo USB |

## Pasos
1. Graba y abre el monitor.
2. En nRF Connect, filtra por la dirección que imprime la placa.
3. Desde `repo/python`: `python -m ble escanear --segundos 5`.
4. Calibra: mide el RSSI medio a 1 m durante 30 s y anótalo.

## Debe verse
- El monitor alterna `iBeacon`, `Eddystone-UID` y `Eddystone-TLM` cada segundo.
- nRF Connect reconoce las tramas: iBeacon con UUID `E0E50046-3478-…`, major 1, minor 46; Eddystone UID e instancia `000000000046`; TLM con 3300 mV y el contador.
- Python imprime las mismas lecturas decodificadas.
- RSSI a 1 m: (pendiente de medir en placa).
