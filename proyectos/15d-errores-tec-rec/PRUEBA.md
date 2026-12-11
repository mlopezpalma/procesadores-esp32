# PRUEBA — 15d-errores-tec-rec

## Material
- El montaje de 15a: una placa con 15d y la otra con 15a (o las dos con 15d).

## Conexiones
| Pin del módulo SN65HVD230 | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| CTX | 21 | 9 | 4 | 4 | 2 | 0 |
| CRX | 22 | 10 | 5 | 5 | 3 | 1 |
| CANH, CANL | a los de la otra placa | | | | | |

## Pasos
1. Carga 15d en una placa y 15a en la otra; observa unos segundos.
2. Quita la alimentación de la otra placa: anota TEC, REC y el estado.
3. Vuelve a alimentarla.
4. Con dos placas 15d, escribe `v` en una (250 kbit/s) y observa; `v` otra vez para volver.
5. Si aparece `BUS-OFF`, escribe `r`.
6. Quita las dos resistencias de 120 Ω y observa con cables de 20 cm y, si puedes, de varios metros.

## Debe verse
- Con el bus sano: `estado en marcha  TEC=0 REC=0`.
- Sin la otra placa: `! error de bus`, `! aviso: > 96`, `! error pasivo` y TEC estable en 128, sin bus-off.
- Al reconectar: `! error activo` y TEC bajando hasta 0.
- Con velocidades distintas: errores en las dos placas; posible `BUS-OFF` y, tras `r`, `! recuperado`.
- Los valores exactos de TEC, REC y del caso sin terminación quedan pendientes de medir en placa.
