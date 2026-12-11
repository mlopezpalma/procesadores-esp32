# Prueba en placa — 23c-registro-gpx

## Material
- Lo de 23a, un módulo microSD por SPI (3,3 V) y una tarjeta formateada en FAT32.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX del GPS → RX del ESP32 | GPIO26 | GPIO18 | GPIO4 | GPIO3 | GPIO2 | GPIO10 |
| RX del GPS ← TX del ESP32 | GPIO27 | GPIO17 | GPIO5 | GPIO10 | GPIO3 | GPIO11 |
| VCC del módulo | 3V3 o 5V (según el módulo) | ídem | ídem | ídem | ídem | ídem |
| GND | GND | GND | GND | GND | GND | GND |
| SCK de la SD | GPIO18 | GPIO36 | GPIO12 | GPIO4 | GPIO21 | GPIO4 |
| MISO de la SD | GPIO19 | GPIO37 | GPIO13 | GPIO5 | GPIO20 | GPIO5 |
| MOSI de la SD | GPIO23 | GPIO35 | GPIO11 | GPIO6 | GPIO19 | GPIO3 |
| CS de la SD | GPIO5 | GPIO34 | GPIO10 | GPIO7 | GPIO18 | GPIO1 |

## Pasos
1. Sube el programa, espera al fijo y da un paseo de unos minutos.
2. Quita la alimentación sin avisar (así se prueba que el archivo queda válido).
3. Lleva la tarjeta al PC y ejecuta `python -m gps mapa ruta-….gpx` en `repo/python`.

## Debe verse
- `SD lista; esperando posición y fecha...` y después una línea por punto: `/ruta-AAAAMMDD-HHMM.gpx: punto N …`.
- En el PC: `N puntos, … m; mapa en ruta.html`, y el mapa con tu recorrido.
- El archivo termina en `</trkseg></trk></gpx>` aunque se haya cortado la alimentación.
