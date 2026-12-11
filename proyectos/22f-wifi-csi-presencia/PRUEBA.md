# Prueba en placa — 22f-wifi-csi-presencia

## Material
- Una placa ESP32, S2, S3, C3 o C6 y un router WiFi de 2,4 GHz que conteste al ping.
- Una habitación en la que puedas salir y entrar.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | solo USB |
| Router | a 3–5 m de la placa, en la misma habitación o en la contigua |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y pon tu red y tu clave.
2. Sube el programa, sal de la habitación y anota la fluctuación durante un minuto.
3. Entra, camina entre la placa y el router, y luego siéntate quieto.

## Debe verse
- `canal … RSSI … dBm` al conectar y una línea por segundo con unos 50 paquetes CSI por segundo.
- Fluctuación baja con la habitación vacía, más alta al caminar e intermedia sentado. Valores y umbral elegido: (pendiente de medir en placa).
- Si salen 0 paquetes, el router no contesta al ping o la placa recibe los paquetes de otro emisor: revisa el BSSID.
