# PRUEBA — 64d-notch-celula-carga

## Material
- Una célula de carga (por ejemplo, de 1 o 5 kg) y un módulo HX711 con la patilla RATE accesible.
- Una placa de cualquier variante.

## Conexiones
| Pin del módulo | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| DT | 32 | 4 | 4 | 4 | 4 | 4 |
| SCK | 33 | 5 | 5 | 5 | 5 | 5 |
| RATE | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |

Célula: rojo a E+, negro a E−, blanco a A− y verde a A+ (colores habituales; compruébalos en la hoja de tu célula).

## Pasos
1. Comprueba con el polímetro que RATE está a 3,3 V: muchos módulos la traen soldada a GND (10 muestras/s).
2. Carga el programa sin peso en la célula (hace la tara al arrancar).
3. Abre el trazador serie de PlatformIO o de Arduino y pon un peso conocido.
4. Ajusta `CUENTAS_POR_GRAMO` hasta que marque el peso.

## Debe verse
- Tres curvas a 10 líneas por segundo: bruto, con notch y diezmado.
- Con un cable largo cerca de un enchufe, el bruto oscila a 30 Hz (plegados a 10 Hz en la impresión); la curva diezmada, no. Pendiente de medir en placa.
