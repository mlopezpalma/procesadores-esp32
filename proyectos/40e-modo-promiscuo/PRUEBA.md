# PRUEBA — 40e Modo promiscuo

## Material
Una placa con WiFi. Úsalo en tu casa o con permiso: el programa no guarda direcciones, pero el modo promiscuo recibe tramas de otros.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| — | solo USB | solo USB | solo USB | solo USB | solo USB |

## Pasos
1. Sube el programa y abre el monitor.
2. Deja que recorra los 13 canales dos veces.
3. Pon un vídeo en el móvil y mira cómo cambia el canal de tu router.

## Debe verse
- Una línea por canal con tramas/s, kB/s, RSSI medio y emisores.
- En el canal del router, muchas más tramas y bytes mientras se ve el vídeo.
- Nunca aparece una dirección MAC.
