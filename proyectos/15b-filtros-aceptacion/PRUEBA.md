# PRUEBA — 15b-filtros-aceptacion

## Material
- El montaje de 15a.

## Conexiones
| Pin del módulo SN65HVD230 | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| CTX | 21 | 9 | 4 | 4 | 2 | 0 |
| CRX | 22 | 10 | 5 | 5 | 3 | 1 |
| CANH, CANL | a los de la otra placa | | | | | |

## Pasos
1. Carga 15b en las dos placas.
2. En el monitor de una de ellas escribe `e` e Intro: pasa a emisora.
3. Observa el monitor de la otra.

## Debe verse
- `Filtro: código 0x24000000 máscara 0x00FFFFFF` en las dos.
- En la receptora, solo `pasa 0x120` … `pasa 0x127`, ocho de cada 64 identificadores (un ciclo cada 3,2 s).
