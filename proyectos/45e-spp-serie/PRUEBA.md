# PRUEBA — 45e-spp-serie

## Material
- Placa ESP32 (clásico; no sirve ninguna otra variante).
- LED con 330 Ω en GPIO 18.
- Móvil Android con «Serial Bluetooth Terminal», o un PC con Linux o Windows.

## Conexiones
| Señal | ESP32 |
|---|---|
| LED (ánodo, con 330 Ω) | GPIO 18 |
| GND | GND |

## Pasos
1. Graba y abre el monitor.
2. Empareja «Fabrica-SPP» desde los ajustes de Bluetooth del móvil o del PC.
3. Android: abre la aplicación, elige el dispositivo y conecta. Windows: mira en «Más opciones de Bluetooth → Puertos COM» el COM saliente y ábrelo con PuTTY. Linux: `bluetoothctl` para emparejar y `rfcomm connect /dev/rfcomm0 <MAC>` (paquete bluez).
4. Escribe `led 1`, `led 0` y `t`.

## Debe verse
- Monitor: `[SPP] cliente conectado` y el texto que escribes en el móvil.
- En el móvil: `ok led 1`, `t = NN,N C`; el LED obedece.
- Lo que escribes en el monitor serie aparece en el móvil.
