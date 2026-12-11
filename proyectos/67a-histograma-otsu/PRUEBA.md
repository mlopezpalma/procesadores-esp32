# Prueba en placa — 67a-histograma-otsu

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Una hoja blanca con un círculo negro dibujado y una lámpara.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense | ESP32-S3-EYE |
|---|---|---|---|
| Programar la ESP32-CAM | 5V, GND, U0T→RXD, U0R→TXD del adaptador; GPIO0 a GND solo al cargar | USB-C | USB |

## Pasos
1. Sube el programa y abre el monitor.
2. Apunta a la hoja; envía `h`.
3. Enciende y apaga la lámpara.

## Debe verse
- Cada segundo: `Otsu t=…, claros … % | histograma … us, Otsu … us, umbral … us` (tiempos pendientes de medir en placa).
- Con `h`, 32 barras con dos jorobas y la marca `<` en el umbral.
- Al cambiar la luz, el umbral se mueve y el porcentaje de claros apenas cambia.
