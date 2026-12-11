# Prueba en placa — 47e-termostato

## Material
- Un C6 o H2 con un módulo de relé (o un LED con 330 Ω para probar), y uno o dos sensores 47a.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| IN del relé | GPIO22 | GPIO22 |
| VCC del relé | 5V | 5V |
| GND | GND | GND |

## Pasos
1. Borra la flash de todas las placas, sube el 47e y, en menos de 180 s, enciende los sensores.
2. Calienta un sensor con la mano por encima de 21,5 °C y deja que se enfríe por debajo de 20,5 °C.
3. Apaga los sensores 15 minutos.

## Debe verse
- `Termostato en el canal …; consigna 21.0 ± 0.5 °C`.
- Las temperaturas con la dirección corta de cada sensor.
- `Calefacción ENCENDIDA` por debajo de 20,5 °C y `apagada` por encima de 21,5 °C.
- Sin datos durante 15 min: `Calefacción apagada`.
