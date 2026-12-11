# Prueba en placa — 23d-pps-hora-utc

## Material
- Lo de 23a con un módulo que saque el pin PPS (los NEO-6M y NEO-M8N de las placas GY lo llevan como «PPS»; algunos solo lo llevan al LED).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX del GPS → RX del ESP32 | GPIO26 | GPIO18 | GPIO4 | GPIO3 | GPIO2 | GPIO10 |
| RX del GPS ← TX del ESP32 | GPIO27 | GPIO17 | GPIO5 | GPIO10 | GPIO3 | GPIO11 |
| VCC del módulo | 3V3 o 5V (según el módulo) | ídem | ídem | ídem | ídem | ídem |
| GND | GND | GND | GND | GND | GND | GND |
| PPS del GPS | GPIO25 | GPIO16 | GPIO6 | GPIO1 | GPIO10 | GPIO2 |

## Pasos
1. Sube el programa y espera al fijo (sin fijo, el PPS no sale o no está alineado con UTC).
2. Déjalo funcionando 10 minutos.

## Debe verse
- `Reloj en hora: … s UTC (+… µs desde el PPS)`.
- Cada 10 s: `N s: deriva ±x,xx ppm; desfase del reloj ±… µs`. La deriva debe quedar estable en unos pocos ppm y el desfase crecer de forma lineal con ella.
- Valor de la deriva de tu placa: (pendiente de medir en placa).
