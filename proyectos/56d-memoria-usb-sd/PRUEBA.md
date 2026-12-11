# Prueba en placa — 56d-memoria-usb-sd

## Material
- ESP32-S3-DevKitC-1 o S2, módulo microSD de 3,3 V y una tarjeta formateada en FAT32.

## Conexiones
| Pin del módulo | S3 y S2 |
|---|---|
| CS | GPIO10 |
| MOSI | GPIO11 |
| SCK | GPIO12 |
| MISO | GPIO13 |
| VCC / GND | 3V3 / GND |

## Pasos
1. Graba por «UART», abre el monitor y enchufa «USB».
2. Abre el disco «Memoria 56d» en el explorador y copia un archivo.
3. Expulsa el disco desde el sistema y pulsa BOOT; espera a que vuelva.
4. Linux: `lsblk` y `dmesg | tail`.

## Debe verse
- `SD: … sectores de 512 B = … MB` en el monitor.
- El disco aparece con su capacidad; el archivo copiado se lee bien tras reenchufar.
- Tras BOOT, `registro.txt` tiene una línea nueva `t=… ms: anotado por el ESP32`.
- `SCSI START STOP: start=0 eject=1` al expulsar.
- Velocidad de copia: (pendiente de medir en placa).
