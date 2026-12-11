# PRUEBA — 45a-escaner-anuncios

## Material
- Una placa ESP32, S3, C3, C6 o H2 y su cable USB.
- Algún aparato BLE cerca: un móvil con nRF Connect anunciando, otra placa con 45b o una pulsera.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | solo USB |

## Pasos
1. `pio run -e esp32c6 -t upload` (cambia el entorno por el de tu placa).
2. `pio device monitor`.
3. Escribe `p` y luego `a` para pasar de escaneo pasivo a activo.
4. En otra terminal, con el monitor cerrado: `python -m ble serie /dev/ttyACM0` desde `repo/python`.

## Debe verse
- `# escaneo activo, intervalo 100 ms, ventana 50 ms`.
- Líneas `ANUNCIO aa:bb:cc:dd:ee:ff conectable rssi=-NN datos=0201...`; con 45b cerca, una que contiene `1107` seguido del UUID al revés y, en activo, `nombre="Fabrica-45b"`.
- En pasivo desaparecen los nombres que solo van en la respuesta al escaneo.
- `python -m ble serie` imprime cada anuncio ya decodificado (flags, nombre, UUID).
