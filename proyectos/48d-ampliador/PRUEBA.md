# Prueba en placa — 48d-ampliador

## Material
- Un C6 o H2 con alimentación por USB, un coordinador (48a o Z2M) y un dispositivo final (47a o 47d).

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Ninguna: el LED RGB de la placa está en GPIO8 | — | — |

## Pasos
1. Abre la red y sube el programa; colócalo a medio camino entre el coordinador y un sitio sin cobertura.
2. Lleva el dispositivo final a ese sitio y reinícialo.
3. Mira el mapa del 48a.

## Debe verse
- `Router 0x… en el canal …` y, cada 30 s, `Vecinos N, hijos M de 20`.
- En el mapa del 48a, el dispositivo final colgando del ampliador.
- Con Identify desde el coordinador, el LED parpadea en azul.
