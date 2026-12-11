# Prueba en placa — 67d-seguir-color

## Material
- Una ESP32-CAM de AI-Thinker con su adaptador USB-serie de 3,3 V (o la base ESP32-CAM-MB), o una XIAO ESP32S3 Sense, o una ESP32-S3-EYE (añade `-DPLACA_S3_EYE` en el entorno `esp32s3`).
- Servo SG90, fuente de 5 V y 2 A, condensador de 470 µF y una pelota roja.

## Conexiones
| Señal | ESP32-CAM | XIAO ESP32S3 Sense |
|---|---|---|
| Señal del servo | GPIO14 | GPIO4 (D3) |
| V+ del servo | 5 V de la fuente | 5 V de la fuente |
| GND | común a fuente, servo y placa | común |

La cámara va sujeta al brazo del servo.

## Pasos
1. Sube el programa con la tarjeta SD fuera (GPIO14 es su CLK).
2. Mueve la pelota despacio de un lado a otro a 50 cm.

## Debe verse
- `color en (cx, cy), N px, servo …° | máscara … us, manchas … us`.
- El servo gira para mantener la pelota en el centro. Si se aleja de ella, cambia el signo de la corrección.
