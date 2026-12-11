# PRUEBA — 16c-anchura-pulsos

## Material
- Una placa de las seis variantes y un cable.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| Generador (salida) | 4 | 4 | 4 | 4 | 6 | 4 |
| RMT RX (entrada) | 18 | 5 | 5 | 5 | 7 | 5 |

Une con un cable los dos pines de la columna de tu placa.

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Deja correr 20 s y apunta media, mínimo y máximo.
3. Quita el cable: debe aparecer el aviso de «Sin datos».

## Debe verse
- `RMT RX en GPIO18, tick 125 ns, 64 símbolos` (48 en S3, C3, C6 y H2).
- Cada segundo: `10 pulsos altos: media … us, min …, max … (pedido 100 us)`. Los valores son mayores que 100 µs por el tiempo de `digitalWrite` y las interrupciones (pendiente de medir en placa).
- Sin cable: `Sin datos: ¿falta el cable GPIO4-GPIO18?`.
