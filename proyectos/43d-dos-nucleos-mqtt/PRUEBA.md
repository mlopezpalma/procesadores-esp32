# Prueba en placa — 43d-dos-nucleos-mqtt

## Material
- Una placa ESP32 o S3 (dos núcleos) y, para comparar, una C3 o C6.
- Un potenciómetro de 10 kΩ entre 3V3 y GND (opcional: sin él el ADC lee ruido).
- Mosquitto en el PC.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| Cursor del potenciómetro | GPIO34 | GPIO1 | GPIO0 | GPIO0 |
| Extremos | 3V3 y GND | 3V3 y GND | 3V3 y GND | 3V3 y GND |

## Pasos
1. Crea `include/secretos.h`, sube a la placa de dos núcleos y abre el monitor.
2. En el PC: `mosquitto_sub -t 'libro/+/adquisicion' -v`.
3. Carga la red de la placa: desde el PC, `ping -i 0.2 IP_DE_LA_PLACA` (cada ping hace trabajar a la pila WiFi y a lwIP en el núcleo 0).
4. Repite con la C3 o la C6.

## Debe verse
- `Red en núcleo 0, adquisición en núcleo 1` (en C3/C6: `núcleo 0` las dos).
- Una línea JSON por segundo con `"perdidas":0`.
- `retraso_max_us` en el ESP32 o el S3 frente al de la C3 o la C6: (pendiente de medir en placa). Se espera que sea menor con dos núcleos.
