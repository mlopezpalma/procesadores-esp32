# Prueba en placa — 57a-telemetria-serie

## Material
- Cualquier placa del libro y un cable USB.

## Conexiones
| Elemento | Conexión |
|---|---|
| USB | PC (en S3: conector «UART»; en C3, C6 y H2: el USB integrado) |

## Pasos
1. Graba y **no** abras el monitor serie (el puerto lo usará Python).
2. Desde `repo/python`: `python -m esp32pc escuchar serie:auto --segundos 10`.
3. `python -m esp32pc orden serie:auto "led 1"` y `"periodo 200"`.
4. `python -m esp32pc escuchar serie:auto --csv t.csv --segundos 60` y `python -m esp32pc dibujar t.csv t.png`.

## Debe verse
- Una línea por segundo: `serie  … t= … ms  4x,xx °C led=0` (el sensor interno marca más que el ambiente).
- `ok led 1`, y el LED RGB azul encendido en las placas que lo tienen.
- Tras `periodo 200`, cinco líneas por segundo.
- `orden serie:auto "periodo 10"` responde `error periodo 10: código o valor no válidos`.
