# Prueba en placa — 06d-sensor-tactil

## Material
- Placa ESP32, ESP32-S2 o ESP32-S3 (las demás no tienen sensor táctil).
- Un cable de 10 cm o una moneda/lámina de cobre como electrodo, mejor cubierta con cinta aislante.

## Conexiones
| Señal | ESP32 | S2 | S3 |
|---|---|---|---|
| PIN_TACTIL (electrodo) | GPIO4 (T0) | GPIO4 (T4) | GPIO4 (T4) |

## Pasos
1. Sube el programa sin tocar el electrodo y abre el monitor serie.
2. Toca el electrodo y suéltalo cinco veces.
3. Repite con la cinta aislante encima.

## Debe verse
- `Línea base: N` (valor que depende del cable: pendiente de medir en placa).
- Al tocar, `TOCADO (lectura …, cambio …)`; al soltar, `suelto (lectura …)`, una sola vez por toque.
- En el ESP32 el cambio impreso es positivo porque el programa invierte el signo: la lectura bruta baja; en S2 y S3, sube.
