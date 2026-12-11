# Prueba en placa — 80b-ota-firmada

**Este proyecto no escribe ningún eFuse.** La firma la comprueba la aplicación con la clase `Update` del núcleo.

## Material
- ESP32, S2, S3, C3 o C6 y su cable USB. Red WiFi y un PC con Python y OpenSSL.
- Para el paso 5: un servidor HTTPS en el PC con un certificado de la CA de `infra/certificados.sh`.

## Conexiones
| Señal | ESP32 | S3 | C3 | C6 |
|---|---|---|---|---|
| Nada externo | — | — | — | — |

## Pasos
1. Sube el programa tal cual, sin `secretos.h`: solo hace la autoprueba del verificador.
2. Genera TU clave (fuera del repositorio): `python -m seguridad.firmar_ota clave ~/claves/ota.pem > ~/claves/ota.pub` y escribe las cabeceras: `python -m seguridad.firmar_ota cabeceras ~/claves/ota.pub ~/claves/ota.pem ../proyectos/80b-ota-firmada/include`.
3. Crea `secretos.h` con tu red, la URL del servidor y su CA. Sube por USB.
4. Cambia algo visible en `setup()`, compila y firma `.pio/build/<entorno>/firmware.bin` con `python -m seguridad.firmar_ota firmar firmware.bin ~/claves/ota.pem firmado.bin`. Sírvelo por HTTPS.
5. En el monitor escribe `OTA`. Debe instalarse y reiniciar en la otra ranura, «A PRUEBA», y validarse.
6. Firma otro binario con una clave distinta y repite: debe salir `OTA rechazada`.
7. Desconecta el router tras una OTA buena, antes de que arranque la nueva: a los 60 s debe volver a la ranura anterior.

## Debe verse
- `Firma buena: ACEPTADA; con un bit cambiado: rechazada` en cada arranque.
- `Ranura app1, A PRUEBA` y después `Imagen validada` tras una OTA correcta.
- Con la clave equivocada, la ranura activa no cambia.
