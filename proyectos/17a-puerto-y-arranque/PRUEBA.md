# PRUEBA — 17a-puerto-y-arranque

## Material
- Una placa de cada variante que tengas y un cable USB de datos.
- En S3 y C6 DevKitC, las dos tomas USB: «UART» (conversor) y «USB» (USB nativo).

## Conexiones
| Entorno | Conector de la placa | Puerto en Linux | En Windows | En macOS |
|---|---|---|---|---|
| `esp32`, `esp32s2`, `esp32s3`, `esp32c3`, `esp32c6`, `esp32h2` | conversor USB-serie («UART») | `/dev/ttyUSB0` (CH9102: `/dev/ttyACM0`) | `COMx` | `/dev/cu.usbserial-…` |
| `esp32s3-cdc`, `esp32c3-cdc`, `esp32c6-cdc`, `esp32h2-cdc` | USB nativo («USB») | `/dev/ttyACM0` | `COMx` | `/dev/cu.usbmodem…` |
| `esp32s2-cdc` | USB nativo (GPIO19/20) | `/dev/ttyACM0` | `COMx` | `/dev/cu.usbmodem…` |

## Pasos
1. `python python/buscar_esp32.py` para ver qué puerto y qué chip USB tiene la placa.
2. `pio run -e esp32s3 -t upload` y `pio device monitor`.
3. Pulsa EN (RST): anota la causa del reinicio y el número de arranques.
4. Escribe `r` + Intro.
5. Repite con `pio run -e esp32s3-cdc -t upload` enchufado al conector «USB».
6. Desenchufa y vuelve a enchufar el cable.

## Debe verse
- `Serial es: UART0 (…)` con los entornos sin `-cdc` y `Serial es: USB-Serial/JTAG integrado (…)` con `esp32s3-cdc`, `esp32c3-cdc`, `esp32c6-cdc` y `esp32h2-cdc` (`USB OTG con TinyUSB` en `esp32s2-cdc`).
- Tras EN: la causa sale como `pin EN externo` o como `encendido (power-on)`, según la variante, porque EN apaga el chip entero; anota cuál da tu placa (pendiente de comprobar en placa). Si sale `encendido`, el contador vuelve a 1.
- Tras grabar por el USB-Serial/JTAG: `periférico USB (p. ej. esptool)`.
- Tras `r`: `esp_restart() por software` y el contador sube en 1.
- Tras desenchufar: `encendido (power-on)` y `Arranques desde el encendido: 1`.
- En S3, C3, C6 y H2: `USB-Serial/JTAG: cable enchufado, terminal abierto` cuando el cable va al conector «USB» y el monitor está abierto.
