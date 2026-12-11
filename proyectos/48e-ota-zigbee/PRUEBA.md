# Prueba en placa — 48e-ota-zigbee

## Material
- Un C6 o H2 y Zigbee2MQTT con un adaptador USB (servidor OTA).

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Ninguna: el LED RGB de la placa está en GPIO8 | — | — |

## Pasos
1. Sube el programa tal cual y únelo a Z2M.
2. Cambia `VERSION_ACTUAL` a `0x01010101` y `VERSION_DESCARGADA` a `0x01010102`, compila y crea la imagen:
   `python -m zigbee.ota .pio/build/esp32h2/firmware.bin libro.ota --version 0x01010101`.
3. Declara la imagen en el índice OTA local de Z2M y pulsa «Comprobar actualizaciones» en su página del dispositivo.
4. Deja que termine; mide cuánto tarda (pendiente de medir en placa).

## Debe verse
- `Firmware 0x01010100` y `En la red; pido imagen nueva`.
- Durante la descarga, `OTA: descargando`; al acabar, el reinicio y `Firmware 0x01010101`.
- Con BOOT pulsado 3 s durante la OTA, no se borra nada.
