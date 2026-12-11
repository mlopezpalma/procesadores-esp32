# Prueba en placa — 70f-medidor-voz-ruido

## Material
- ESP32 DevKitC o ESP32-S3-DevKitC-1, INMP441, un broker Mosquitto en el PC.

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| MIC SCK | GPIO26 | GPIO5 |
| MIC WS | GPIO25 | GPIO6 |
| MIC SD | GPIO33 | GPIO15 |
| MIC VDD | 3V3 | 3V3 |
| MIC L/R, GND | GND | GND |

## Pasos
1. Rellena `include/secretos.h` y graba; en el PC: `mosquitto_sub -t 'libro/+/ruido' -v`.
2. 30 s de silencio; 30 s con un ventilador; 30 s hablando; 30 s dando palmadas.
3. Si tienes un sonómetro, compara su lectura (Z o C) con `leq` en el silencio y con el ventilador.

## Debe verse
- Cada 10 s un JSON: `{"leq":…,"leq_voz":null,"leq_ruido":…,"voz_pct":0}` en silencio.
- Al hablar, `voz_pct` sube y `leq_voz` supera a `leq_ruido`; con palmadas o con el ventilador, `voz_pct` debe quedar bajo (valores pendientes de medir en placa).
- La diferencia con el sonómetro es la falta de calibración: pendiente de medir en placa.
