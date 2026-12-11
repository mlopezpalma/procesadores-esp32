# Prueba en placa — 06c-dac-generador

## Material
- Placa ESP32 o ESP32-S2 (las demás no tienen DAC).
- Osciloscopio. Opcional: resistencia de 1 kΩ y condensador de 47 nF (filtro de reconstrucción).

## Conexiones
| Señal | ESP32 | S2 |
|---|---|---|
| DAC canal 0: seno de 100 Hz (sonda 1) | GPIO25 | GPIO17 |
| DAC canal 1: coseno de 1 kHz (sonda 2) | GPIO26 | GPIO18 |
| GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Mide frecuencia y amplitud de las dos salidas.
3. Pon el filtro RC en el canal 0 (1 kΩ en serie, 47 nF a GND) y compara la forma con y sin filtro.

## Debe verse
- `Seno de 100 Hz en el canal 0, coseno de 1000 Hz en el canal 1`.
- Canal 0: un seno escalonado (100 escalones por periodo) de 100 Hz entre ≈ 0 V y ≈ 3,3 V; con el RC, los escalones casi desaparecen.
- Canal 1: un coseno de ≈ 1 kHz. Amplitud y frecuencia exactas: pendientes de medir en placa.
