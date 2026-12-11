# PRUEBA — 53a-placas-ethernet

## Material
- Una WT32-ETH01 (con un adaptador USB-serie de 3,3 V), una Olimex ESP32-POE o una LilyGO T-ETH-Lite ESP32-S3.
- Un cable de red a un conmutador con DHCP e Internet.

## Conexiones
| Placa | Entorno | Qué conectar |
|---|---|---|
| WT32-ETH01 | `wt32eth01` | Adaptador USB-serie: TX→RX0 (GPIO3), RX→TX0 (GPIO1), GND; IO0 a GND para grabar |
| ESP32-POE | `esp32poe` | USB de la placa (no la alimentes a la vez por PoE y USB si no es la versión ISO) |
| T-ETH-Lite | `tethlite` | USB de la placa |

## Pasos
1. `pio run -e <entorno> -t upload` y `pio device monitor`.
2. Con el cable puesto, pulsa EN. Luego desenchufa y vuelve a enchufar el cable.
3. Desde el PC: `ping esp-cable.local`.
4. Pon `IP_FIJA = true` con una IP libre de tu red y repite.

## Debe verse
- `ETH arrancado`, `Enlace arriba: 100 Mbit/s, dúplex`, la IP, la MAC y los tiempos de enlace e IP (pendiente de medir en placa).
- `DNS: pool.ntp.org = …` y `mDNS: esp-cable.local`.
- Cada 10 s, `Hora: AAAA-MM-DD hh:mm:ss` con la hora peninsular.
- Al desenchufar: `Enlace o IP perdidos`; al enchufar, la secuencia otra vez.
