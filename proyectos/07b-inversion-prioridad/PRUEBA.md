# Prueba en placa — 07b-inversion-prioridad

## Material
- Placa ESP32, S2, S3, C3, C6 o H2. No hace falta conectar nada.

## Conexiones
| Señal | Todas |
|---|---|
| Solo el cable USB | — |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Anota cinco pares de líneas.

## Debe verse
- Pares de líneas alternas cada ≈ 2,6 s:
  `semáforo binario: ALTA esperó ≈ 240 ms` y `mutex: ALTA esperó ≈ 40 ms` (predicción del capítulo 7; las cifras reales: pendientes de medir en placa).
- Nunca `ALTA no terminó en 2 s`.
