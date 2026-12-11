# PRUEBA — 39f Ahorro de energía con WiFi conectado

## Material
Placa con WiFi (mejor un C6 y un router WiFi 6 para probar TWT), un amperímetro o medidor de corriente USB (o un INA219, capítulo de sensores) y una fuente de 3,3 V.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Amperímetro en serie | pin 3V3 | pin 3V3 | pin 3V3 | pin 3V3 | pin 3V3 |

Para medir el chip y no la placa, alimenta por 3V3 con el USB desconectado (sin USB no hay monitor: escribe las órdenes antes con USB).

## Pasos
1. Crea `include/secretos.h`, sube el programa y comprueba la conexión con el monitor.
2. Envía `n`, `m` y `x` y mide la corriente media de cada modo durante 60 s.
3. En el C6 con router WiFi 6, envía `t` y mide otra vez.
4. Anota también el DTIM de tu router (en su configuración).

## Debe verse
- «modo de ahorro: …» tras cada orden; en el C6, «TWT pedido: ESP_OK» (o un error si el router no es WiFi 6).
- Corriente: `n` > `m` > `x` (pendiente de medir en placa; compárala con el capítulo).
