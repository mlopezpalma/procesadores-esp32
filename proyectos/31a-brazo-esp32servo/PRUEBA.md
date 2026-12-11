# Prueba en placa — 31a-brazo-esp32servo

## Material
- Brazo de sobremesa de tres ejes con servos de modelismo (base, hombro y codo).
- Fuente de 5–6 V y 2 A o más para los servos, con un condensador de 470 µF junto a los conectores.
- Una regla o papel milimetrado pegado a la mesa; PC con Python 3 y pyserial para `repo/python/robot/mando_brazo.py`.

## Conexiones
| Servo | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| Base (señal) | GPIO25 | GPIO4 | GPIO18 | GPIO10 |
| Hombro (señal) | GPIO26 | GPIO5 | GPIO19 | GPIO11 |
| Codo (señal) | GPIO27 | GPIO6 | GPIO20 | GPIO12 |
| Alimentación de los servos | fuente aparte; GND común con la placa | igual | igual | igual |

## Pasos
1. Sin montar los brazos sobre los servos, sube el programa: los servos van a la postura inicial (base 90°, hombro 90°, codo 60° de servo).
2. Monta los brazos para que la postura sea: base mirando al frente, brazo vertical y antebrazo horizontal.
3. `?` en el monitor: debe responder la posición de la punta en mm.
4. `p 150 50 60 1000` y mide dónde queda la punta.
5. `p 300 0 70 1000`: debe responder `error inalcanzable` sin moverse.
6. Cierra el monitor y, desde `repo/python`, `python -m robot.mando_brazo --puerto <tu puerto> --cuadrado 40`.

## Debe verse
- `# brazo listo` y `estado 120.0 0.0 170.0 0.0 90.0 -90.0`.
- `ok 18.4 45.6 -88.3` y `fin 150.0 50.0 60.0`; posición medida de la punta: (pendiente de medir en placa).
- El cuadrado de 40 mm dibujado en el aire, con movimientos suaves sin tirones; error de cierre: (pendiente de medir en placa).

**Seguridad:** servos con fuente aparte; manos fuera del alcance del brazo; corta la fuente de los servos si alguno zumba contra su tope.
