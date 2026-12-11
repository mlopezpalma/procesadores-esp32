# PRUEBA — 45f-a2dp-altavoz

## Material
- Placa ESP32 (clásico).
- Módulo MAX98357A y un altavoz de 4–8 Ω.
- Móvil o PC con música.

## Conexiones
| MAX98357A | ESP32 |
|---|---|
| BCLK | GPIO 26 |
| LRC | GPIO 25 |
| DIN | GPIO 22 |
| VIN | 5 V |
| GND | GND |

## Pasos
1. Graba y abre el monitor.
2. Empareja «Fabrica-Altavoz» desde el móvil o el PC y reproduce música.
3. Cambia de canción y baja el volumen desde el móvil.

## Debe verse
- `[A2DP] conexión: Connected` y `[A2DP] audio: Started`.
- `[AVRCP] 0x01 <título>` al cambiar de canción (si el reproductor envía metadatos).
- La música suena sin cortes con el móvil a 1–2 m (calidad: pendiente de medir en placa).
