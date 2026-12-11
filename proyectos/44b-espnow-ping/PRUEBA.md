# Prueba en placa — 44b-espnow-ping

## Material
- Dos placas con WiFi (ESP32, S2, S3, C3 o C6). Sin router.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna | — | — | — | — | — |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `secretos.h` y cambia las claves (las mismas en las dos placas).
2. Sube el programa a las dos y abre los dos monitores.
3. Pon `USAR_CIFRADO = false`, vuelve a subir a las dos y compara.
4. Pon `USAR_LR = true` en las dos y repite a 1 m y a la máxima distancia a la que aún llegan los pongs.
5. Sube el programa con claves distintas a cada placa.

## Debe verse
- `Par MAC (inicio yo, cifrado)` en una y `(contesto, cifrado)` en la otra.
- Cada 10 s, en la iniciadora: `RTT µs: min … mediana … p95 … max … | perdidos 0/100 | sin ACK MAC 0`.
- Valores de RTT con y sin cifrado y con LR: (pendiente de medir en placa). El cálculo del capítulo predice el tiempo en el aire; el resto es software.
- Paso 5: las placas se descubren (la difusión no va cifrada) pero no hay pongs: `Ningún pong en 100 pings`.
