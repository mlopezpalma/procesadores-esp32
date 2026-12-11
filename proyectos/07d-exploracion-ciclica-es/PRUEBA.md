# PRUEBA — 07d — Exploración cíclica de entradas y salidas

## Material
- Placa ESP32, S3, C3, C6 o H2.
- 4 pulsadores, un potenciómetro de 10 kΩ, 4 LED con 330 Ω cada uno.
- Opcional: osciloscopio o analizador lógico en la salida de diagnóstico.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| E1 marcha → pulsador → GND | GPIO23 | GPIO4 | GPIO5 | GPIO21 | GPIO22 |
| E2 paro → pulsador → GND | GPIO22 | GPIO5 | GPIO6 | GPIO22 | GPIO14 |
| E3 → pulsador → GND | GPIO21 | GPIO6 | GPIO7 | GPIO23 | GPIO0 |
| E4 → pulsador → GND | GPIO19 | GPIO7 | GPIO10 | GPIO3 | GPIO1 |
| Cursor del potenciómetro (extremos a 3V3 y GND) | GPIO34 | GPIO1 | GPIO3 | GPIO2 | GPIO2 |
| S1 → 330 Ω → LED → GND | GPIO18 | GPIO15 | GPIO0 | GPIO18 | GPIO10 |
| S2 → 330 Ω → LED → GND | GPIO25 | GPIO16 | GPIO1 | GPIO19 | GPIO11 |
| S3 → 330 Ω → LED → GND | GPIO26 | GPIO17 | GPIO4 | GPIO20 | GPIO12 |
| S4 → 330 Ω → LED → GND | GPIO27 | GPIO18 | GPIO20 | GPIO7 | GPIO13 |
| Diagnóstico → sonda | GPIO33 | GPIO8 | GPIO21 | GPIO6 | GPIO4 |

## Pasos
1. Compila y sube: `pio run -e esp32 -t upload`; abre el monitor: `pio device monitor -b 115200`.
2. Deja la placa quieta 10 s y copia cinco líneas del monitor.
3. Pulsa MARCHA: se enciende S1. Suéltalo: sigue encendido. Pulsa PARO: se apaga.
4. Mantén E3 pulsado: S2 se enciende a los 2 s; al soltar se apaga.
5. Pulsa E4 varias veces: S4 cambia una vez por pulsación.
6. Gira el potenciómetro por encima del 70 %: S3 parpadea; bájalo del 60 %: se apaga.
7. Escribe `c 1500` e Intro: copia cinco líneas. Escribe `c 12000`: debe aparecer `PARADA` y apagarse los LED. Escribe `c 0` y `r`.
8. Con el osciloscopio en la salida de diagnóstico, mide la anchura del pulso y su periodo.
9. **Copia la salida** en la hoja de pruebas del libro con la placa y la fecha.

## Debe verse
- Una línea por segundo: `ciclo med … max … us  jitter … us  desb 0  perd 0  E=… S=… A=…/…`.
- Sin carga extra: tiempo medio y máximo muy por debajo de 1000 µs, `desb 0` y `perd 0`.
- Con `c 1500`: unos 500 ciclos y 500 desbordes por segundo, otros tantos avisos perdidos, y el temporizador de E3 tarda unos 4 s.
- Con `c 12000`: `PARADA` y los cuatro LED apagados hasta escribir `r` (tras `c 0`).
- En el osciloscopio: un pulso por milisegundo, de la anchura del tiempo de ciclo.
