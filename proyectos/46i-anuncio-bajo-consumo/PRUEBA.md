# PRUEBA — 46i-anuncio-bajo-consumo

## Material
- Placa con BLE, otra con 46b (o un móvil con nRF Connect).
- Para medir: un medidor de corriente en serie con la alimentación (por ejemplo un INA219 del capítulo de sensores, un Power Profiler o un multímetro con registro) y la placa alimentada por 3V3 sin el USB.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | 3V3 y GND a través del medidor |

## Pasos
1. Graba (con `-DDEPURAR` en `build_flags` para ver el tiempo despierto por el monitor; luego quítalo).
2. Con 46b cerca, observa una lectura cada 10 s.
3. Mide la corriente media durante 5 min y el pico y la duración de cada despertar.

## Debe verse
- En 46b: una medida nueva cada 10 s con el contador `n` que sube de uno en uno (formato pvvx, humedad 0 %).
- Corriente media, carga por despertar y duración: (pendiente de medir en placa). El capítulo calcula ≈ 1 mA con un despertar supuesto de 200 ms a 50 mA.
