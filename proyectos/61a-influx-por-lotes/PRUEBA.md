# PRUEBA — 61a BME280 a InfluxDB por lotes

## Material
Placa ESP32, S2, S3, C3 o C6; módulo BME280 (dirección 0x76); los servicios de `infra/series` en marcha en el PC o en la Raspberry Pi.

## Conexiones
| Pin del BME280 | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO8 | GPIO6 | GPIO6 |
| SCL | GPIO22 | GPIO9 | GPIO9 | GPIO7 | GPIO7 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND y SDO | GND | GND | GND | GND | GND |

## Pasos
1. Crea en InfluxDB un token de solo escritura en el bucket `libro` y ponlo en `include/secretos.h` con la WiFi y la URL.
2. Sube el programa y abre el monitor serie.
3. Tras 2 minutos, abre en Grafana el panel «Placas del libro» y elige la placa en la variable.
4. Para el contenedor de InfluxDB (`docker compose stop influxdb`) 3 minutos y vuelve a arrancarlo.

## Debe verse
- Cada minuto: `lote de 6 líneas: 204; pendientes 0 B, perdidas 0`.
- Con InfluxDB parado: `lote de 6 líneas: -1; pendientes …` y el número de bytes crece unos 600 B por minuto.
- Al volver: un 204 y `pendientes 0 B`; en Grafana la curva no tiene hueco en esos 3 minutos.
