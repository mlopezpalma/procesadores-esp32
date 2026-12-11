# Prueba en placa — 68c-caras-espdl

## Material
- Una ESP32-S3-EYE (8 MB de flash y PSRAM octal).

## Conexiones
| Pin del módulo | ESP32-S3-EYE |
|---|---|
| Cámara | integrada (pines en `camara.h`) |

## Pasos
1. Sube los modelos a LittleFS: `pio run -e esp32s3 -t uploadfs`.
2. Sube el programa y abre el monitor serie a 115 200 baudios.
3. Ponte delante de la cámara a 0,5–1 m con buena luz: debe aparecer `cara …`.
4. Envía `e` para inscribirte. Aléjate, vuelve y mira el `id` y la similitud.
5. Pide a otra persona que se ponga delante: debe salir `desconocida`.

## Debe verse
- `cara 0.9x en [x0,y0]-[x1,y1]` cuando hay una cara, y nada cuando no la hay.
- Tras `e`, `→ inscrita (id 1)`; después, `id 1, similitud 0.6–0.9` para ti.
- Tiempos de detección y reconocimiento: (pendiente de medir en placa). Espressif publica para el S3 32,5 ms del modelo MSR, 5,9 ms del MNP por candidato y 252,1 ms del MFN (README de los componentes).
- Si nunca detecta una cara, prueba `DL_IMAGE_PIX_TYPE_RGB565LE` en `main.cpp` (orden de los bytes del RGB565).
