# PRUEBA — 65b-efectos-y-dinamica

## Material
- El mismo montaje que 65a (INMP441, MAX98357 y altavoz). Mejor un ESP32-S3 con PSRAM (por ejemplo, N8R8), aunque funciona sin ella.

## Conexiones
Las de 65a.

## Pasos
1. Carga el programa; anota si dice `PSRAM si` o `PSRAM no`.
2. Activa cada efecto con su letra: `e` eco, `r` reverberación, `t` trémolo, `d` distorsión, `c` compresor, `p` puerta, `a` CAG.
3. Con `c`, habla bajo y alto: la ganancia del compresor que imprime baja al hablar alto.

## Debe verse
- Cada 2 s: la carga, el estado de cada efecto (`+` o `-`) y la ganancia del compresor en dB.
- Eco a 0,35 s; reverberación que se apaga en un segundo y medio; trémolo a 5 Hz. Carga pendiente de medir en placa.
