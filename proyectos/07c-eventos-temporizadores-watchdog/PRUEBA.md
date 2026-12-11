# Prueba en placa — 07c-eventos-temporizadores-watchdog

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- LED con 330 Ω y pulsador.

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| PIN_LED → 330 Ω → LED → GND | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| PIN_PULSADOR → pulsador → GND | GPIO23 | GPIO7 | GPIO21 | GPIO22 |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Pulsa el botón varias veces, despacio.
3. Escribe `b` y pulsa Intro. Espera 10 s.

## Debe verse
- El LED parpadea (500 ms encendido, 500 ms apagado).
- Tras pulsar: como mucho 2 s después, `pulsación + datos nuevos: N veces`; 3 s después de la última pulsación, `3 s sin pulsar desde la última pulsación`.
- Tras `b`: `vigilada: me cuelgo …`; unos 5 s después, el aviso del watchdog de tareas que nombra a `vigilada`, el reinicio y, al arrancar, `El reinicio anterior lo provocó el TWDT`.
