# Prueba en placa — 27b-tmc2209-stallguard

> **Seguridad.** Prueba el *homing* primero con el motor suelto y frenándolo con la mano, no contra un tope rígido. Ajusta el umbral antes de montarlo en la máquina. Condensador de ≥ 100 µF junto a VMOT; nunca desconectes el motor con tensión.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Módulo TMC2209 (huella de A4988, con pata PDN_UART accesible), motor NEMA 17, fuente de 12–24 V, condensador de 100 µF/35 V, resistencia de 1 kΩ.

## Conexiones
| TMC2209 | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| STEP | GPIO25 | GPIO4 | GPIO4 | GPIO18 | GPIO10 |
| DIR | GPIO26 | GPIO5 | GPIO5 | GPIO19 | GPIO11 |
| EN | GPIO27 | GPIO6 | GPIO10 | GPIO20 | GPIO12 |
| PDN_UART ← RX (directo) | GPIO18 | GPIO17 | GPIO6 | GPIO10 | GPIO4 |
| PDN_UART ← TX (por 1 kΩ) | GPIO19 | GPIO18 | GPIO7 | GPIO11 | GPIO5 |
| DIAG | GPIO34 | GPIO7 | GPIO3 | GPIO21 | GPIO13 |
| MS1, MS2 | GND (dirección 0) | igual | igual | igual | igual |
| VMOT / GND | fuente, con GND común | igual | igual | igual | igual |

## Pasos
1. Sube el programa: debe decir `conexión UART: bien`.
2. `g 3200` y `g 0`: anota los valores `SG=` en marcha libre. Frena el eje con la mano y mira cómo bajan.
3. `s 1` (SpreadCycle) y `g 3200`: escucha la diferencia con `s 0`. Vuelve a `s 0`.
4. Elige el umbral: `u N` con 2·N entre el valor frenado y el libre.
5. `h`: frena el eje con la mano durante el *homing*.
6. `c 400` y `c 800`: comprueba el valor de IRUN que imprime.

## Debe verse
- `pos=… SG=…` cada 100 ms durante los movimientos; SG alto en vacío y bajo al frenar (valores pendientes de medir en placa).
- Con `h`, `tope en … ms, SG=…` y `en casa` al frenar; `sin tope` a los 8 s si no lo frenas.
- `IRUN=26 -> 826 mA` aproximadamente con `c 850` (R(SENSE) = 0,11 Ω).
