# PRUEBA — 40g WiFi y dos núcleos

## Material
Un ESP32 o un S3 (dos núcleos) y el router de casa.

## Conexiones
| Señal | ESP32 | S3 |
|---|---|---|
| — | solo USB | solo USB |

## Pasos
1. Crea `include/secretos.h`, sube el programa y abre el monitor.
2. Deja correr al menos dos ciclos (80 s).
3. **Copia la salida** en la hoja de pruebas con la placa y la fecha: son los datos de la tabla del capítulo.

## Debe verse
- «WiFi conectado; carga de red en el núcleo 0».
- Cada 20 s una línea `control en núcleo 0: … vueltas/s, peor desvío … µs, … datagramas/s` y otra con el núcleo 1.
- Con el control en el núcleo 1, el peor desvío es mucho menor (pendiente de medir en placa).
