# Prueba en placa — 04c-temporizador-hardware

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Opcional: osciloscopio o analizador lógico.

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| PIN_ONDA (sonda) | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Anota diez líneas de cada reloj.
3. Con el osciloscopio, mide la frecuencia de PIN_ONDA.

## Debe verse
- Cada segundo dos líneas: `hardware  1000 avisos  periodo min … us  max … us` y lo mismo para `esp_timer`.
- Unos 1000 avisos por segundo en los dos; el mínimo y el máximo de cada uno: pendientes de medir en placa.
- En PIN_ONDA, una onda cuadrada de 500 Hz (un flanco por alarma).
