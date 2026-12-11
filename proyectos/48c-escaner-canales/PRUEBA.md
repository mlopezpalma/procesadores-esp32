# Prueba en placa — 48c-escaner-canales

## Material
- Un C6 (escanea WiFi y Zigbee) o un H2 (solo Zigbee). Mejor sin ninguna red Zigbee abierta cerca: el escáner es un dispositivo final y podría unirse a ella.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Ninguna: solo USB | — | — |

## Pasos
1. Sube el programa y abre el monitor en los dos primeros segundos.
2. Anota las redes WiFi, las redes Zigbee y la energía de cada canal.
3. Repite con el microondas encendido cerca o con una descarga grande por WiFi.

## Debe verse
- En el C6, la lista de redes WiFi con su canal y su RSSI.
- La tabla de los canales 11 a 26 con su energía en dBm y si un WiFi visto los pisa.
- `Recomendado: canal N`, que cambia si cambia el entorno.
