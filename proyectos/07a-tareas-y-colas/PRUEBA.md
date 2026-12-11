# Prueba en placa — 07a-tareas-y-colas

## Material
- Placa ESP32, S2, S3, C3, C6 o H2. No hace falta conectar nada.

## Conexiones
| Señal | Todas |
|---|---|
| Solo el cable USB | — |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Deja correr un minuto y anota las cifras de pila libre de cada tarea.

## Debe verse
- Cada segundo: `bloque hasta n=… : media 20.5xx` (los números aleatorios están entre 20,000 y 20,999).
- Cada 2 s: `cola 0/20  perdidas 0  | pila libre (bytes): prod …  cons …  vig …`. La cola casi siempre vacía y 0 perdidas. Las cifras de pila: pendientes de medir en placa.
