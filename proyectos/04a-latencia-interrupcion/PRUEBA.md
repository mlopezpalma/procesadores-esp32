# Prueba en placa — 04a-latencia-interrupcion

## Material
- Placa ESP32, S2, S3, C3, C6 o H2 y cable USB.
- Un cable dupont macho-macho.
- Opcional: osciloscopio de dos canales (≥ 20 MHz).

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| PIN_SALIDA (cable a ENTRADA) | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| PIN_ENTRADA | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| PIN_ESPEJO (sonda 2) | GPIO21 | GPIO6 | GPIO20 | GPIO12 |
| GND (pinza de las sondas) | GND | GND | GND | GND |

## Pasos
1. `pio run -e <entorno> -t upload` y `pio device monitor`.
2. Une PIN_SALIDA con PIN_ENTRADA con el cable.
3. Si tienes osciloscopio: sonda 1 en PIN_SALIDA, sonda 2 en PIN_ESPEJO, disparo en flanco de subida del canal 1.
4. Anota tres informes seguidos (mínimo, media y máximo) y la frecuencia de CPU que imprime al arrancar.

## Debe verse
- Al arrancar: `CPU a 240 MHz. Une GPIO18 con GPIO19.` (la frecuencia y los pines según la placa).
- Cada 2 s: `Latencia (us): min … media … max …  (0 perdidas)`. Valores: pendientes de medir en placa.
- Sin el cable: `Sin flancos: revisa el cable SALIDA-ENTRADA.`
- En el osciloscopio, el flanco de PIN_ESPEJO llega algo después que el de PIN_SALIDA; ese retraso es la latencia más el tiempo de `gpio_set_level`.
