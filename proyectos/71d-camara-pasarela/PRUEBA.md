# Prueba en placa — 71d-camara-pasarela

## Material
- ESP32-CAM de AI-Thinker (con adaptador USB-serie) o XIAO ESP32S3 Sense.
- Un PC con la pasarela de `repo/python/llm` (o la API simulada para probar sin clave).

## Conexiones
| Elemento | Conexión |
|---|---|
| Cámara | la de la placa (conector de la propia placa) |
| USB | PC (alimentación y monitor serie) |

## Pasos
1. Arranca la pasarela como en 71c y rellena `include/secretos.h` con la IP del PC y el token `cambia-esto-2`.
2. Graba (en la ESP32-CAM, con IO0 a GND al encender) y abre el monitor.
3. Escribe `foto` y después `foto ¿Cuántas personas hay?`.

## Debe verse
- `JPEG de 640 × 480, … B` (el tamaño depende de la escena; pendiente de medir en placa).
- `HTTP 200 en … ms`, la descripción y los tokens. Con la API simulada: «Veo 1 imagen(es)…».
