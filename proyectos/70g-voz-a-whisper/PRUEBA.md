# Prueba en placa — 70g-voz-a-whisper

## Material
- Una placa con WiFi (ESP32, S2, S3, C3 o C6), un INMP441 y un LED con 330 Ω.
- Un PC en la misma red con faster-whisper 1.2.1 (`pip install faster-whisper==1.2.1`) o whisper.cpp.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| MIC SCK (BCLK) | GPIO26 | GPIO5 | GPIO5 | GPIO4 | GPIO18 |
| MIC WS | GPIO25 | GPIO6 | GPIO6 | GPIO5 | GPIO19 |
| MIC SD | GPIO33 | GPIO8 | GPIO15 | GPIO7 | GPIO21 |
| LED (ánodo, con 330 Ω) | GPIO23 | GPIO9 | GPIO9 | GPIO10 | GPIO10 |
| MIC VDD | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| MIC L/R, GND | GND | GND | GND | GND | GND |

## Pasos
1. En el PC: `cd repo/python && python -m voz.pasarela --token cambia-esto --motor faster-whisper --modelo small --reducir`.
2. Rellena `include/secretos.h` con la IP del PC y el token; graba y abre el monitor.
3. Calla 2 s y di «enciende la luz»; después «pon la luz al 30 por ciento», «baja la luz» y «apaga la lámpara».
4. Di «enciende la tele»: no debe pasar nada.

## Debe verse
- `… s enviados: HTTP 200 en … ms`, `Oído: «Enciende la luz.»` y `Lámpara al 100 %` (tiempo de ida y vuelta pendiente de medir en placa).
- En la consola de la pasarela, la orden y los tiempos de cada etapa, sin el texto (salvo con `--registrar-texto`).
- Con «enciende la tele», HTTP 200 con `"orden": null` y la lámpara sin cambios.
