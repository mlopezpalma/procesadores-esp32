# PRUEBA — 49d-coap-lampara

## Material
- ESP32-C6 o ESP32-H2, LED y resistencia de 330 Ω, la red de 49b.
- Para el PC: un border router (OTBR en una Raspberry Pi con un RCP, la placa ESP Thread BR o el de Home Assistant).

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| LED (ánodo, con 330 Ω) | GPIO 18 | GPIO 10 |
| Cátodo del LED | GND | GND |

## Pasos
1. Mismo `secretos.h` que 49b. Graba y anota la ML-EID que imprime.
2. Con 49e en otra placa, pulsa BOOT.
3. Desde el PC, con la ruta por el border router: `python -m thread temp <dirección OMR>` y `python -m thread luz <dirección> 1`.

## Debe verse
- `CoAP en coap://[fd…]/luz y /temp`.
- `Luz encendida` / `Luz apagada` con cada pulsación de 49e y con cada PUT del PC.
- El PC imprime la temperatura del chip (unos grados por encima del ambiente).
