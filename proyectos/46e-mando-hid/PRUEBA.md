# PRUEBA — 46e-mando-hid

## Material
- Placa con BLE y un módulo de joystick analógico (dos potenciómetros y pulsador), alimentado a 3,3 V.

## Conexiones
| Joystick | ESP32 | S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| VRx | GPIO 34 | GPIO 1 | GPIO 0 | GPIO 4 |
| VRy | GPIO 35 | GPIO 2 | GPIO 1 | GPIO 5 |
| SW | GPIO 32 | GPIO 10 | GPIO 3 | GPIO 10 |
| +5V del módulo | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |

## Pasos
1. Graba con el joystick suelto (calibra el centro al arrancar).
2. Empareja «Fabrica-Mando». En Windows abre `joy.cpl`; en Linux, `jstest /dev/input/js0` o `evtest`; en Android, una web de prueba de mandos en Chrome.
3. Mueve el joystick y pulsa su botón y BOOT.

## Debe verse
- Los ejes X e Y recorren todo el rango y vuelven al centro sin temblar (zona muerta).
- Botón 1 = pulsador del joystick; botón 2 = BOOT.
