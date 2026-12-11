# Prueba en placa — 28a-esc-pwm-y-dshot

> **Seguridad.** **Sin hélice.** Motor atornillado a la mesa. Interruptor de emergencia que corte la alimentación del ESC. Fuente de laboratorio con límite de corriente o batería con fusible. No unas el cable rojo (BEC) del ESC a la placa alimentada por USB. LiPo: cargador equilibrador, bolsa ignífuga, nunca por debajo de 3,3 V por celda.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- ESC con su motor (sin hélice); para DShot, un ESC que lo admita (DShot300).
- Fuente o batería con fusible e interruptor.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| Señal del ESC en modo PWM | GPIO25 | GPIO4 | GPIO4 | GPIO18 | GPIO10 |
| Señal del ESC en modo DShot | GPIO26 | GPIO5 | GPIO5 | GPIO19 | GPIO11 |
| Masa del conector de señal del ESC | GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa con el ESC sin alimentar. Abre el monitor serie.
2. Conecta la señal en el pin del modo que quieras probar y alimenta el ESC: debe armarse (pitidos).
3. Escribe `t 5`, `t 10` y `0`. Deja de escribir y espera 2 s con el motor girando.
4. Con un analizador lógico en el pin DShot, captura y decodifica con `python -m decodificadores dshot captura.csv --modo 300 --canal D0=DSHOT`.

## Debe verse
- `DShot300 en GPIO…: listo`.
- `acelerador 10.0 % -> PWM 1100 us, DShot 247 (trama 0x…)` y el motor girando despacio.
- A los 2 s sin órdenes: `plazo agotado: acelerador a 0` y el motor se para.
- El decodificador muestra tramas con el valor 247 y sin errores de CRC.
