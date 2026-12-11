# PRUEBA — 46g-ble5-emisor

## Material
- Una placa S3, C3, C6 o H2 con 46g y otra con 46h (receptor); batería USB para alejar el emisor.

## Conexiones
| Elemento | Conexión |
|---|---|
| Emisor | USB o batería |

## Pasos
1. Graba 46g y abre el monitor: `PHY 1M, 0 dBm`.
2. Con 46h a 1 m, anota las líneas `RESUMEN`.
3. Aleja el emisor en pasos de 5 m (pasillo o exterior) hasta que `recibidas/esperadas` baje del 50 %.
4. Pulsa `c` (Coded S=8) y repite. Prueba `+` y `-`.

## Debe verse
- Con 1M y con Coded, `RESUMEN phy=1` o `phy=3` respectivamente.
- Distancia con 50 % de recepción en 1M y en Coded: (pendiente de medir en placa). El cálculo del capítulo predice entre 1,7 y 2,4 veces más con Coded S=8.
