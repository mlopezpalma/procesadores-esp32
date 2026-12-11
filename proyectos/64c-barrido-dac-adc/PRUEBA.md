# PRUEBA — 64c-barrido-dac-adc

## Material
- ESP32 o ESP32-S2 (tienen DAC), una resistencia de 10 kΩ y un condensador de 100 nF.

## Conexiones
| Pin del módulo | ESP32 | S2 |
|---|---|---|
| DAC → R1 (10 kΩ) | 25 | 17 |
| R1 ↔ C1 → ADC | 34 | 1 |
| C1 (100 nF) a GND | GND | GND |

## Pasos
1. Monta el RC en la placa de prototipos: DAC → R1 → nudo → ADC, y C1 del nudo a GND.
2. Carga el programa y abre el monitor serie; el barrido tarda algo menos de un minuto.
3. Copia la tabla CSV.

## Debe verse
- Una línea por frecuencia: `f_hz, f_aparente_hz, amplitud_v, fir_db, butter_db`, y `fin`.
- La amplitud del ADC baja al subir f (el RC corta hacia 159 Hz): unos 3 dB menos a 159 Hz.
- `fir_db` y `butter_db` ≈ 0 dB por debajo de 30 Hz y −3 dB hacia 50 Hz en el Butterworth.
- 600, 900 y 1100 Hz aparecen como 400, 100 y 100 Hz (aliasing). Valores pendientes de medir en placa.
