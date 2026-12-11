# PRUEBA — 18b-ethernet-lan8720

## Material
- Una placa ESP32 (solo el ESP32 clásico tiene MAC Ethernet entre las del libro).
- Un módulo LAN8720 con oscilador de 50 MHz y patilla de habilitación del oscilador (por ejemplo, el de Waveshare), o una placa con Ethernet integrada (Olimex ESP32-POE, WT32-ETH01), que ya trae el cableado.
- Un cable de red a un enrutador con DHCP.

## Conexiones
| Señal del LAN8720 | GPIO del ESP32 |
|---|---|
| TX_EN | 21 |
| TXD0 | 19 |
| TXD1 | 22 |
| RXD0 | 25 |
| RXD1 | 26 |
| CRS_DV | 27 |
| MDC | 23 |
| MDIO | 18 |
| REF_CLK / salida del oscilador de 50 MHz | 0 |
| Habilitación del oscilador | 4 |
| 3V3 y GND | 3V3, GND |

Cables de menos de 5 cm, o mejor una placa con Ethernet integrada: a 50 MHz, la longitud importa (capítulo 12).

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Pulsa EN con el cable de red conectado y luego desconectado.

## Debe verse
- `Enlace: 100 Mbit/s, completo dúplex, PHY en 0` e `IP …  MAC …`.
- Cada 10 s: `[… s] IP …, enlace 100 Mbit/s`.
- Si la placa no arranca o entra en modo de descarga, el oscilador está tirando de GPIO0 en el reinicio: comprueba que su habilitación va al GPIO4.
- Si `ETH.begin` falla: la dirección del PHY puede ser 1 en tu módulo; cambia `PHY_DIR`.
