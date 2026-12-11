# Prueba en placa — 04b-antirrebote

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Pulsador de botón (mejor uno barato: rebota más).
- Para la segunda parte: dos resistencias de 10 kΩ y un condensador de 1 µF.

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| PIN_PULSADOR (a un lado del pulsador) | GPIO23 | GPIO7 | GPIO21 | GPIO22 |
| Otro lado del pulsador | GND | GND | GND | GND |

Segunda parte (RC): 10 kΩ de 3,3 V al nodo A; pulsador de A a GND; 10 kΩ de A al pin; 1 µF del pin a GND.

## Pasos
1. Sube el programa y abre el monitor serie.
2. Pulsa 20 veces sin filtro RC y anota los tres contadores.
3. Monta el RC, reinicia la placa y repite las 20 pulsaciones.

## Debe verse
- Una línea por segundo con novedades: `brutos N | bloqueo ISR M | muestreo K`.
- Sin RC: `brutos` mayor o igual que 20 (los rebotes suman flancos); `bloqueo ISR` y `muestreo` en 20. Cifras exactas: pendientes de medir en placa.
- Con RC: los tres contadores en 20, o casi.
