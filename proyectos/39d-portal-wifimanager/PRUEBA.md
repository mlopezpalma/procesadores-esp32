# PRUEBA — 39d Portal cautivo con WiFiManager

## Material
Una placa con WiFi y su botón BOOT, y un móvil.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Botón BOOT | GPIO0 | GPIO0 | GPIO0 | GPIO9 | GPIO9 |

## Pasos
1. Sube el programa y abre el monitor.
2. Si nunca se configuró: únete desde el móvil a `placa-config`. La página se abre sola (o abre `http://192.168.4.1`).
3. Pulsa «Configure WiFi», elige tu red, escribe la clave y un broker MQTT, y guarda.
4. Pulsa RESET: debe conectarse sin portal.
5. Mantén BOOT pulsado más de 3 s con la placa en marcha.

## Debe verse
- Primera vez: «portal abierto: únete a la red placa-config».
- Tras guardar: «broker guardado: …» y «conectada: 192.168.…».
- Tras el RESET, «conectada» directamente y el broker guardado en las líneas de cada 10 s.
- Con BOOT 3 s: «borrando la red guardada y reiniciando» y vuelve el portal.
