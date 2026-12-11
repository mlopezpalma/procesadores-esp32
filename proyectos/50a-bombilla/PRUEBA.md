# PRUEBA — 50a-bombilla

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- LED con resistencia de 330 Ω.
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| LED (ánodo, con 330 Ω) | GPIO 4 | GPIO 4 | GPIO 18 | GPIO 10 |
| Pulsador | BOOT (GPIO 0) | BOOT (GPIO 9) | BOOT (GPIO 9) | BOOT (GPIO 9) |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. Enciende y apaga desde la app y con BOOT; mantén BOOT 5 s para borrar los fabrics. Comprueba los códigos con `python -m matter codigos --disc 0x494 --pin 20251949 --pid 0x8000`.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- `Código manual: 10132512360`, el mismo que calcula Python; lee el QR impreso con `python -m matter leer MT:…` y comprueba VID, PID, discriminador 1172 y código 20251949; `OnOff = 1`/`0` con cada orden y el LED obedece.
