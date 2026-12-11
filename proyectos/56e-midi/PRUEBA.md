# Prueba en placa — 56e-midi

## Material
- El montaje de 56a más un LED con una resistencia de 330 Ω en GPIO6.
- Un programa MIDI: Linux `amidi`/`aseqdump`; Windows y macOS, un DAW o MIDI-OX (Windows) / Configuración de Audio MIDI (macOS).

## Conexiones
| Señal | S3 y S2 |
|---|---|
| VRx, VRy, SW | GPIO1, GPIO2, GPIO4 |
| B1 | GPIO5 |
| LED (ánodo, por 330 Ω) | GPIO6 |

## Pasos
1. Graba, enchufa «USB». Linux: `amidi -l` y `aseqdump -p "Fabrica MIDI 56e"`.
2. Pulsa B1, mueve el joystick y pulsa BOOT.
3. Envía una nota a la placa: `amidi -p hw:1,0,0 -S '90 3C 7F'` y luego `'80 3C 00'`.

## Debe verse
- `Note on 0, note 64, velocity 100` al pulsar B1 y `Note off` al soltar.
- `Control change 0, controller 1, value …` al mover X; `Pitch bend` al mover Y.
- El LED se enciende con la nota y se apaga con su note off; el monitor imprime `USB-MIDI 09 90 3C 7F`.
