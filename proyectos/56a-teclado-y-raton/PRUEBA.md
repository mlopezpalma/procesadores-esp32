# Prueba en placa — 56a-teclado-y-raton

## Material
- ESP32-S3-DevKitC-1 (o una placa S2) y dos cables USB de datos.
- Joystick KY-023 y un pulsador.

## Conexiones
| Señal | S3 y S2 |
|---|---|
| VRx del joystick | GPIO1 |
| VRy del joystick | GPIO2 |
| SW del joystick | GPIO4 |
| B1 (el otro terminal a GND) | GPIO5 |
| VCC / GND del joystick | 3V3 / GND |
| Conector «USB» de la placa (GPIO19/20) | al PC |
| Conector «UART» | al PC, para grabar y ver el monitor |

## Pasos
1. Graba por el conector «UART» y abre el monitor serie.
2. Enchufa también el conector «USB». Abre un editor de texto.
3. Mueve el joystick, pulsa su botón, pulsa B1 y después BOOT.
4. Linux: `lsusb -d 303a:` y `sudo usbhid-dump -d 303a:0002`. Windows: Administrador de dispositivos → «Dispositivos de interfaz humana». macOS: Información del sistema → USB.

## Debe verse
- El monitor imprime `56a: centro …` con valores cerca de 2048.
- El puntero se mueve y hace clic; B1 escribe `Hola desde el ESP32: 56a` y salta de línea.
- BOOT imprime `raton parado` y el puntero deja de moverse.
- En macOS, la primera vez sale el asistente de teclado: elige la distribución ISO española.
- Probado en: Windows (pendiente), Linux (pendiente), macOS (pendiente).
