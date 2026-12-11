# Prueba en placa — 56b-mando-de-juegos

## Material
- El montaje de 56a.

## Conexiones
| Señal | S3 y S2 |
|---|---|
| VRx, VRy, SW del joystick | GPIO1, GPIO2, GPIO4 |
| B1 | GPIO5 |
| Conector «USB» | al PC |

## Pasos
1. Graba por «UART» y enchufa el conector «USB».
2. Linux: `jstest /dev/input/js0` (paquete joystick) o `evtest`. Windows: Win+R, `joy.cpl`, Propiedades. macOS: una web de prueba de mandos en el navegador (API Gamepad).
3. Mueve el joystick y pulsa los botones.

## Debe verse
- El monitor imprime una línea por cada cambio: `x=  87 y=   0 botones=0x0000`.
- En reposo, ninguna línea (no hay informes si nada cambia).
- B1 enciende el botón 0 (A), el pulsador del joystick el 13 (THUMBL) y BOOT el 11 (START).
- Probado en: Windows (pendiente), Linux (pendiente), macOS (pendiente).
