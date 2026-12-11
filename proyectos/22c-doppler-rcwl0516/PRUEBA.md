# Prueba en placa — 22c-doppler-rcwl0516

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo RCWL-0516.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 / C3 / H2 | C6 |
|---|---|---|---|
| VIN (4–28 V) | 5V (VIN) | 5V | 5V |
| OUT (3,3 V) | GPIO27 | GPIO4 | GPIO2 |
| GND | GND | GND | GND |

## Pasos
1. Sube el programa y aléjate del módulo unos segundos.
2. Camina hacia él desde lejos y después quédate quieto.
3. Pon una lámina de cartón y luego una de aluminio entre tú y el módulo.

## Debe verse
- `MOVIMIENTO` al moverte y `reposo; OUT estuvo alta … ms` unos 2 s después de quedarte quieto (duración por defecto según el análisis de J. Desbonnet).
- El cartón no detiene la detección; el aluminio sí. Alcance medido: (pendiente de medir en placa).
