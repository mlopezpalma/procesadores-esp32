# Prueba en placa — 66e-boton-deep-sleep

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Pulsador, resistencia de 10 kΩ, condensador de 100 nF y tarjeta microSD.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Pulsador (a GND) | GPIO13 | GPIO2 (D1) | botón BOOT (GPIO0), ya montado |
| 10 kΩ a 3V3 y 100 nF a GND | en GPIO13 | en GPIO2 | no hace falta |
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |

## Pasos
1. Sube el programa; la placa se duerme enseguida.
2. Pulsa el botón y suéltalo. Repite tres veces.
3. Mide la corriente de la placa dormida con un polímetro en serie con la alimentación.

## Debe verse
- `Durmiendo: pulsa el botón`; con cada pulsación, `/img_000N.jpg: … bytes` y `Pulsación -> foto: … ms`.
- Fotos XGA (1024 × 768) en la tarjeta.
- Corriente dormida y tiempo de pulsación a foto: pendientes de medir en placa.
