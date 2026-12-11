# Prueba en placa — 66a-foto-sd

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Una tarjeta microSD de 32 GB o menos, en FAT32.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |
| microSD | ranura de la placa (SDMMC 1 bit) | ranura de la placa base (SPI, CS = GPIO21) | ranura (SDMMC 1 bit) |

## Pasos
1. En la ESP32-CAM, puentea GPIO0 a GND, pulsa RESET, sube con `pio run -e esp32 -t upload`, quita el puente y pulsa RESET.
2. Abre el monitor a 115 200 baudios.
3. Envía `f` cinco veces.
4. Saca la tarjeta y abre las fotos en el PC.

## Debe verse
- `Cámara: sensor PID 0x26 en ESP32-CAM (AI-Thinker), PSRAM … KB` (algo menos de 4096) (0x26 = OV2640; 0x3660 u 0x5640 en la XIAO).
- Una línea por foto: `/foto_0001.jpg: 800x600, … bytes; captura … ms, SD … ms`, con tiempos que se apuntan (pendiente de medir en placa).
- Fotos de 800 × 600 nítidas; tras un reinicio, la numeración sigue donde se quedó.
