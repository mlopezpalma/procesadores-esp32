# PRUEBA — 16b-nec-infrarrojos

## Material
- Una placa de las seis variantes.
- Un receptor de infrarrojos de 38 kHz (TSOP38238 o similar, 3,3 V), un LED infrarrojo de 940 nm, un transistor NPN (2N2222 o BC337), una resistencia de 1 kΩ para la base y otra para el LED (ver el capítulo 16).
- Para la prueba sin infrarrojos: solo un cable.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX (base del NPN, por 1 kΩ) | 4 | 4 | 4 | 4 | 6 | 4 |
| RX (OUT del TSOP) | 18 | 5 | 5 | 5 | 7 | 5 |
| VS del TSOP | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND del TSOP y emisor del NPN | GND | GND | GND | GND | GND | GND |

Prueba en bucle: añade `build_flags = -DPRUEBA_EN_BUCLE` al entorno y une TX con RX con un cable (sin TSOP ni LED).

## Pasos
1. `pio run -e esp32c3 -t upload` y `pio device monitor`.
2. Pon el LED a 10-20 cm del receptor, apuntándole.
3. Apunta al receptor con el mando de un televisor y pulsa una tecla.

## Debe verse
- Cada 2 s: `Enviado  dir=0x00 orden=0x2A` seguido de `Recibido dir=0x00 orden=0x2A (34 simb.)`, con la orden creciendo de uno en uno.
- Con un mando NEC: `Recibido dir=… orden=…` y, si mantienes la tecla, `Recibido repetición` cada 110 ms aproximadamente.
- Con un mando de otro protocolo: `Trama no válida (…)`.
