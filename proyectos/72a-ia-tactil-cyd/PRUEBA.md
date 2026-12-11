# Prueba en placa — 72a-ia-tactil-cyd

## Material
- Placa ESP32-2432S028R («Cheap Yellow Display»), con su pantalla ILI9341 y su táctil XPT2046.

## Conexiones
| Elemento | Conexión |
|---|---|
| Pantalla y táctil | los de la propia placa |
| USB | PC (alimentación y monitor serie) |

## Pasos
1. Borra la flash (`pio run -e cyd -t erase`) para que no quede una calibración antigua en Preferences.
2. Graba, abre el monitor y toca el centro de las tres cruces.
3. Toca, mantén pulsado más de 0,6 s y desliza el dedo de un lado a otro.
4. Repite con el original de `ia-original/` (tras arreglar solo `y0`, como en el ejercicio).

## Debe verse
- Tres cruces que forman un triángulo; después, `Toque`, `Pulsacion larga` y `Deslizamiento` en el monitor.
- Con el original arreglado solo en `y0`: cruces en diagonal y un toque que cae lejos del dedo, o ninguna calibración guardada (pendiente de comprobar en placa).
