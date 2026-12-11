# Prueba en placa — 21b-caida-libre-y-golpes

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2 alimentada por USB con un cable largo, o por batería.
- Un módulo ADXL345 con SDO a GND (dirección 0x53) y CS a 3V3 (modo I2C).
- Un cojín o una almohada.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| INT1 | GPIO4 | GPIO4 | GPIO4 (C3) / GPIO2 (C6) | GPIO4 |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Da un golpe seco con el dedo sobre el módulo.
3. Deja caer la placa y el sensor juntos desde 50 cm y desde 1 m sobre el cojín.

## Debe verse
- `Listo: deja caer la placa sobre un cojín`.
- Con el golpe: `GOLPE`.
- Con la caída: `CAÍDA LIBRE`, luego `GOLPE` y la altura estimada. El capítulo predice ≈ 452 ms de caída desde 1 m. Alturas estimadas: (pendiente de medir en placa).
- Si el cojín es muy blando, el golpe no llega a 3 g y no se calcula la altura: baja `UMBRAL_TAP`.
