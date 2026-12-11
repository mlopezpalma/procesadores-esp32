# Prueba en placa — 20b-bme280-modo-forzado

BME280 en modo forzado.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo BME280 (comprueba que es BME280 y no BMP280: el BMP280 no mide humedad).

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| SDO | GND (0x76) | GND | GND | GND |

## Pasos
1. Sube el programa; la primera línea sale al momento y después una por minuto.
2. Escribe `r` (una por segundo) y después `n` (modo normal ×16) y deja 10 min en cada modo.
3. Escribe la presión al nivel del mar del aeropuerto más cercano, por ejemplo `p1018.5`.

## Debe verse
- `# modo forzado, una línea cada 60000 ms` y líneas `ms,T_C,HR_pct,p_hPa,rocio_C,altitud_m`.
- Presión entre 900 y 1050 hPa según tu altitud; punto de rocío menor que la temperatura.
- Con `p` ajustado, la altitud cerca de la de tu mapa (±10 m).
- Diferencia de temperatura entre el modo forzado y el normal ×16: (pendiente de medir en placa).
