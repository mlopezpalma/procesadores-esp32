# Prueba en placa — 20f-luz-bh1750-veml7700

BH1750 y VEML7700.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo BH1750 (GY-302) y un módulo VEML7700.
- Una linterna o el flash del móvil.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| ADDR del BH1750 | GND (0x23) | GND | GND | GND |

## Pasos
1. Pon los dos sensores uno junto al otro, mirando al mismo sitio.
2. Sube el programa y anota los valores en penumbra, con la luz de la habitación y junto a una ventana.
3. Tapa los dos sensores con la mano.

## Debe verse
- `BH1750 sí, VEML7700 sí` y una línea por segundo `ms,BH1750_lx,VEML7700_lx,cociente,VEML_lx_cuenta`.
- Tapados: los dos cerca de 0 lx. Junto a la ventana: miles de lx.
- El cociente cambia con el tipo de luz (LED, incandescente, sol): (pendiente de medir en placa).
