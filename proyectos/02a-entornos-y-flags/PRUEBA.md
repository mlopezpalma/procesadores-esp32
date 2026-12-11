# Prueba en placa — 02a-entornos-y-flags

## Material
- Placa, cable USB, un LED y una resistencia de 330 Ω.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| Ánodo del LED (por 330 Ω) | GPIO4 | GPIO4 | GPIO4 | GPIO4 | GPIO2 | GPIO4 |
| Cátodo del LED | GND | GND | GND | GND | GND | GND |

## Pasos
1. `pio run -e <entorno> -t upload` y `pio device monitor -e <entorno>`.
2. En S3, repite con el entorno `esp32s3_depura` y lanza PIO Debug: debe parar en `setup()`.

## Debe verse
- «Firmware 1.2.0, entorno <entorno>, LED en GPIOn», con la hora del PC delante (filtro `time`).
- Una línea de log `[I]` cada 2 s con el duty.
- El LED sube y baja de brillo con un periodo de 2 s, sin saltos visibles.
