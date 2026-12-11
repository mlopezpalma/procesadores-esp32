# PRUEBA — 17b-eventos-usb-cdc

## Material
- Una placa S3, C3, C6 o H2 con dos conectores: el del conversor USB-serie («UART») y el del USB integrado («USB»). Si tu placa solo tiene uno, comprueba en su esquema a cuál de los dos va.
- Dos cables USB de datos.

## Conexiones
| Conector | Para qué | Puerto en Linux |
|---|---|---|
| «UART» (conversor) | registro de eventos (Serial0) | `/dev/ttyUSB0` |
| «USB» (integrado) | puerto de pruebas (Serial, CDC) | `/dev/ttyACM0` |

## Pasos
1. `pio run -e esp32s3 -t upload` por cualquiera de los dos conectores.
2. Abre el registro: `pio device monitor -p /dev/ttyUSB0`.
3. En otra terminal abre y cierra el puerto CDC: `pio device monitor -p /dev/ttyACM0` y luego Ctrl+C.
4. Escribe `hola` + Intro en el monitor del CDC.
5. Desenchufa y vuelve a enchufar el cable del conector «USB».

## Debe verse
- En el registro, cada 3 s: `estado: cable sí, terminal cerrado, …`.
- Al abrir el CDC: `USB: terminal abierto en el PC`; al cerrarlo, `USB: terminal cerrado o cable fuera`.
- En el CDC, cada 3 s `hola desde ESP32-S3` y el eco `HOLA`.
- Al reenchufar: `USB: reinicio del bus (host enumera)` y el contador de reinicios sube.
