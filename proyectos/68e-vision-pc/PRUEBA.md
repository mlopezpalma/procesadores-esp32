# Prueba en placa — 68e-vision-pc

## Material
- Una ESP32-CAM o una ESP32-S3-EYE, una red WiFi de 2,4 GHz y un PC con Python, OpenCV y el modelo `object_detection_yolox_2022nov.onnx` de OpenCV Zoo.

## Conexiones
| Pin del módulo | ESP32-CAM | ESP32-S3-EYE |
|---|---|---|
| Cámara | integrada | integrada |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y pon tu WiFi.
2. Sube el programa; el monitor serie dice `Vídeo en http://IP/flujo`. Ábrelo en el navegador.
3. En el PC, desde `repo/python`: `python -m tinyml.vision_pc --ip IP --modelo object_detection_yolox_2022nov.onnx --ver`.
4. Ponte delante de la cámara.

## Debe verse
- En el navegador, el vídeo en directo.
- En el PC, `x img/s  n objetos, m personas` y la ventana con las cajas.
- En el monitor serie de la placa, `El PC ve 1 personas` cuando estás delante, y `Sin noticias del PC` si paras el programa del PC.
- Imágenes por segundo en el PC: (pendiente de medir en placa).
