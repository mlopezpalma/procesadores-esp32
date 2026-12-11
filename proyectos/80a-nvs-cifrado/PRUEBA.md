# Prueba en placa — 80a-nvs-cifrado

**Este proyecto no escribe ningún eFuse.** Solo lee el estado del arranque seguro y del cifrado de flash.

## Material
- Cualquier placa del libro (ESP32, S2, S3, C3, C6 o H2) y su cable USB.
- En el PC, `repo/python` con pyserial para `python -m seguridad.provision`.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| Nada externo | — | — | — | — | — |

## Pasos
1. Borra la flash entera la primera vez (`pio run -t erase`): `nvs_keys` debe estar vacía para que se generen las claves.
2. Sube el programa y abre el monitor a 115 200 baudios.
3. Escribe `ESTADO`: arranque seguro y cifrado de flash, «desactivado» en una placa nueva.
4. Escribe `DEMO`.
5. Cierra el monitor y, desde `repo/python`: `python -m seguridad.provision /dev/ttyUSB0 wifi_clave` (en Windows, `COM3`); escribe la clave cuando la pida.
6. Abre el monitor y escribe `LEE wifi_clave`: dice que existe y su tamaño, nunca el valor.
7. Reinicia la placa y repite `LEE wifi_clave`: sigue ahí (las claves XTS se leen de `nvs_keys`).

## Debe verse
- Al arrancar: `nvs_keys en 0xe000, marca encrypted = 0` y, la primera vez, `Primera vez: genero las claves XTS`.
- Con `DEMO`: `En «nvs» (normal): SE LEE EN CLARO` y `En «nvs_cif» (cifrado): no aparece`, y después `Leído con la API: clave-de-prueba-1234`.
- `PON wifi_clave: ESP_OK (… B)` tras la provisión.
