# Prueba en placa — 23g-rfid-rc522

## Material
- Una placa ESP32, S2, S3, C3 o C6 (el H2 no está: su MOSI por defecto es un pin de arranque).
- Un módulo RC522 con tarjeta y llavero MIFARE de 13,56 MHz.

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| SDA (es el CS) | GPIO5 | GPIO34 | GPIO10 | GPIO7 | GPIO18 |
| SCK | GPIO18 | GPIO36 | GPIO12 | GPIO4 | GPIO21 |
| MOSI | GPIO23 | GPIO35 | GPIO11 | GPIO6 | GPIO19 |
| MISO | GPIO19 | GPIO37 | GPIO13 | GPIO5 | GPIO20 |
| RST | GPIO4 | GPIO33 | GPIO14 | GPIO1 | GPIO22 |
| 3.3V | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND |
| IRQ | sin conectar | | | | |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Acerca la tarjeta y el llavero, de uno en uno.
3. Copia un UID en `AUTORIZADAS`, vuelve a subir el programa y repite.

## Debe verse
- `Firmware Version: 0x92 = v2.0` (o 0x91). Si sale 0x00 o 0xFF, revisa el SPI.
- `UID: xx xx xx xx  SAK 08  MIFARE 1KB  -> denegado` y, tras autorizarla, `-> PERMITIDO`.
- Distancia máxima de lectura: (pendiente de medir en placa). La hoja de datos dice «hasta 50 mm», según la antena.
