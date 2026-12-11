# PRUEBA — 12e-esclavo-spi

## Material
- Dos placas ESP32 (pueden ser de variantes distintas).
- Cinco cables cortos, masa común incluida.

## Conexiones
Cada placa usa sus propios pines SPI; se unen las señales del mismo nombre.

| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| SCK | 18 | 36 | 12 | 6 | 6 | 4 |
| MISO | 19 | 37 | 13 | 5 | 2 | 0 |
| MOSI | 23 | 35 | 11 | 7 | 7 | 5 |
| CS | 4 | 34 | 10 | 10 | 18 | 1 |
| GND | GND | GND | GND | GND | GND | GND |

## Pasos
1. Placa esclava: `pio run -e esp32c3 -t upload` (el entorno de su variante, sin `maestro-`).
2. Placa maestra: `pio run -e maestro-esp32 -t upload` (el entorno `maestro-` de su variante).
3. Abre un monitor serie para cada placa.

## Debe verse
- Esclavo: `Recibidos 256 bits: maestro n=0`, `maestro n=1`…
- Maestro: `Enviado: maestro n=1   Recibido: esclavo n=0`. El esclavo responde con el texto que preparó antes de la transacción, así que va un número por detrás.
- Si se desconecta CS, el esclavo deja de imprimir y no se cuelga el maestro.
