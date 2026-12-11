# Prueba en placa — 05c-mcpwm-tiempo-muerto

## Material
- Placa ESP32, S3, C6 o H2 (S2 y C3 no tienen MCPWM).
- Osciloscopio de dos canales o analizador lógico de ≥ 24 MHz.
- No conectes transistores de potencia en esta prueba.

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| PIN_ALTO (canal 1) | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| PIN_BAJO (canal 2) | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Mide la frecuencia de cada canal y el hueco entre la bajada de uno y la subida del otro.
3. Escribe `10`, `50` y `90` y repite la medida.

## Debe verse
- `Ciclo 50 % -> comparador en 200 de 400 ticks`.
- Dos ondas de 20 kHz, una el negativo de la otra, que **nunca** están a 1 a la vez.
- Un hueco de 1 µs con las dos a 0 en cada conmutación (valor exacto: pendiente de medir en placa).
