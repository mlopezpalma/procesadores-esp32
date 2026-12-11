# PRUEBA — 46j-caudal

## Material
- Placa con BLE; PC con Bluetooth y Python con bleak 3.1.0, o un móvil con nRF Connect.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | solo USB |

## Pasos
1. Graba y abre el monitor.
2. Desde `repo/python`: `python -m ble caudal --segundos 20`.
3. Repite con el ESP32 clásico (sin 2M) y con un C6 o S3.

## Debe verse
- Monitor: `MTU 247: 244 B útiles…` (o menos si el PC no acepta 247), `Intervalo N ms`, `PHY tx=2 rx=2` en las variantes BLE 5, y cada segundo `NNN,N kbit/s útiles`.
- Python: `NNN,N kbit/s, N bloques, 0 perdidos`.
- Caudal medido en cada sistema: (pendiente de medir en placa); el techo calculado está en el capítulo.
