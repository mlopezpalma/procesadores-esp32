# Prueba en placa — 02b-api-nucleo-3

## Material
- Placa, cable USB, un LED, una resistencia de 330 Ω y un potenciómetro de 10 kΩ.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| Ánodo del LED (por 330 Ω) | GPIO4 | GPIO4 | GPIO4 | GPIO4 | GPIO2 | GPIO4 |
| Cursor del potenciómetro | GPIO34 | GPIO1 | GPIO1 | GPIO1 | GPIO1 | GPIO1 |
| Extremos del potenciómetro | 3V3 y GND | igual | igual | igual | igual | igual |

## Pasos
1. Sube el entorno de la placa y abre el monitor.
2. Gira el potenciómetro de un extremo al otro despacio.

## Debe verse
- Ningún mensaje «no tiene ADC en este chip».
- Una línea cada 0,5 s: el número de aviso sube de 1 en 1 y `t` crece de 500 000 en 500 000 µs (± unos µs).
- `ADC` de unos pocos mV a cerca de 3300 mV al girar el potenciómetro, y `duty` de 0 a 4095.
- El brillo del LED sigue al potenciómetro.
