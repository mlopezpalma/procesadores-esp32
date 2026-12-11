# PRUEBA — 49f-dormido

## Material
- ESP32-H2 (mejor por su receptor de 25 mA) o C6, la red de 49b con al menos un router.
- Para medir: amperímetro en serie con la alimentación de 3,3 V o un medidor tipo Power Profiler.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| USB | conector USB | conector USB |

## Pasos
1. Mismo `secretos.h`. Graba y abre el monitor.
2. En 49b (o con la CLI en un router): comprueba que 49f es hijo.
3. Mide la corriente media durante 5 minutos.

## Debe verse
- `49f: SED, sondeo cada 5000 ms`, `Rol: child` y `49f t=… -> líder: ok` cada minuto.
- En 49b, la línea `UDP de [fd…]:4949 -> 49f t=…`.
- Corriente media (pendiente de medir en placa): con la CPU despierta, del orden de miliamperios, no de microamperios.
