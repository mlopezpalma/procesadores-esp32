# PRUEBA — 49b-lider

## Material
- ESP32-C6 o ESP32-H2. Para la red de tres nodos: otra placa con 49c y una tercera con 49f.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| USB | conector USB | conector USB |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y cambia la clave (la misma en 49b…49f).
2. Graba 49b y abre el monitor; después enciende 49c y 49f.
3. Apaga 49b un minuto y vuelve a encenderlo.

## Debe verse
- `Cambio de rol: leader` a los pocos segundos y el informe cada 10 s con RLOC16 `0x..00`.
- `UDP de [fd..]:4949 -> 49c n=1 t=…` cada 10 s y `49f t=…` cada minuto.
- Al apagar 49b, 49c pasa a líder de su propia partición; al volver, las particiones se fusionan (49b puede quedar como router).
