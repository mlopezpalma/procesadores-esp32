# Prueba en placa — 47c-interruptor-enlazado

## Material
- Dos placas C6 o H2: una con el 47c (interruptor y coordinador) y otra con la bombilla 47b.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Botón | BOOT (GPIO9) de la placa | BOOT (GPIO9) de la placa |

## Pasos
1. Borra la flash de las dos (`pio run -t erase`), sube el 47c y abre su monitor.
2. En menos de 180 s, enciende la bombilla 47b.
3. Pulsa BOOT en el 47c; después, mantenlo más de 2 s.
4. Apaga el 47c y comprueba que la bombilla sigue con su último estado; enciéndelo y pulsa de nuevo.

## Debe verse
- `Red creada en el canal 25, PAN 0x…; abierta 180 s`.
- La tabla de enlaces con la dirección de la bombilla, cada 10 s.
- Cada pulsación corta: `Toggle enviado` y el LED del endpoint 10 cambia.
- Pulsación larga: `La luz dice que está encendida` (o apagada).
