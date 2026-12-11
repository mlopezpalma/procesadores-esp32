# PRUEBA — 46f-provision-wifi

## Material
- Placa ESP32, S3, C3 o C6; móvil con la aplicación «ESP BLE Provisioning» (Espressif, Android o iOS); una red WiFi de 2,4 GHz.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | USB; se usa el botón BOOT |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y cambia la PoP.
2. Graba y abre el monitor; mantén BOOT 3 s al arrancar para borrar una red anterior.
3. En la aplicación, «Provision New Device», escanea el QR del monitor (o elige «PROV_FABRICA» e introduce la PoP), elige la red y la contraseña.
4. Reinicia la placa.

## Debe verse
- `[prov] esperando a la aplicación por BLE` y el QR.
- `[prov] recibida la red «…»` (sin la contraseña), `[prov] credenciales correctas y guardadas`, `[wifi] IP 192.168.x.y`.
- Tras reiniciar, `[wifi] IP …` sin pasar por la aplicación.
- Con una contraseña mala: `[prov] fallo: contraseña mala o red no vista`.
