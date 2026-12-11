# Prueba en placa — 44a-espnow-difusion

## Material
- Dos o más placas con WiFi (ESP32, S2, S3, C3 o C6, mezcladas). No hace falta router.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna | — | — | — | — | — |

## Pasos
1. Sube el programa a todas las placas y abre un monitor por placa.
2. Separa las placas poco a poco (misma habitación, otra habitación, otra planta) y anota el RSSI.
3. Cambia `CANAL` a 1 en una sola placa.

## Debe verse
- Al arrancar: `MAC …, canal 6, ESP-NOW v…, hasta … B` (250 B con ESP-NOW v1.0; 1470 B con v2.0).
- Cada 2 s, en cada placa, un `<- MAC difusión RSSI -xx dBm` por cada otra placa.
- RSSI a 1 m, a 10 m y a través de una pared: (pendiente de medir en placa).
- Paso 3: la placa del canal 1 deja de oír a las demás y las demás dejan de oírla: ESP-NOW no cambia de canal solo.
