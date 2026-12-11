# PRUEBA — 50c-enchufe

## Material
- ESP32-S3, C3 o C6 (Matter sobre WiFi) o ESP32-C6/H2 (Matter sobre Thread, con un border router en la red).
- Módulo de relé de 5 V con optoacoplador o transistor (entrada a 3,3 V) y una carga de baja tensión.
- Un controlador: Home Assistant con Matter Server, Google Home, Apple Home, Alexa o chip-tool en Linux.

## Conexiones
| Señal | S3 | C3 | C6 | H2 |
|---|---|---|---|---|
| Relé IN | GPIO 5 | GPIO 5 | GPIO 19 | GPIO 11 |
| Relé VCC | 5V | 5V | 5V | 5V |
| Relé GND | GND | GND | GND | GND |

## Pasos
1. `pio run -e <entorno> -t erase` la primera vez (borra fabrics viejos) y `pio run -e <entorno> -t upload -t monitor`.
2. Con el móvil (Bluetooth activado) o con chip-tool: añade el dispositivo con el QR o el código manual que imprime.
3. Conecta y desconecta desde la app y con BOOT.

## Debe verse
- `Código manual: …` y `QR: https://project-chip.github.io/…` al arrancar; tras la puesta en marcha, `Puesto en marcha: sí`.
- `Enchufe conectado`/`desconectado` y el clic del relé. Si va al revés, cambia `RELE_ACTIVO_ALTO`.
