# Prueba en placa — 76a-camara-inteligente

## Material
- XIAO ESP32S3 Sense con su cámara (OV5640 en las unidades actuales; OV2640 u OV3660 en las primeras) y una microSD de hasta 32 GB en FAT32.
- Interruptor de palanca, LED rojo y resistencia de 330 Ω.
- `include/secretos.h` con la WiFi, el broker y el usuario y la clave de la web (copia `secretos.ejemplo.h`).
- Un PC con Mosquitto (o la base del capítulo 60) y Python con `paho-mqtt` y `Pillow`.

## Conexiones
| Elemento | XIAO ESP32S3 Sense |
|---|---|
| Interruptor de privacidad, un terminal | GPIO1 (D0) |
| Interruptor de privacidad, el otro | GND |
| LED rojo (ánodo) a través de 330 Ω | GPIO2 (D1) |
| Cátodo del LED | GND |

## Pasos
1. Sube el programa con el interruptor abierto (modo normal) y abre el monitor serie: `Temas en libro/<id>/vigilancia/...` y `# 76a en marcha`. El LED se enciende.
2. En el PC: `mosquitto_sub -t 'libro/+/vigilancia/#' -v -F '%t %l'` (muestra el tamaño de cada mensaje, no los bytes de la foto).
3. Apunta la cámara a una pared y espera 30 s: ningún evento.
4. Ponte delante a unos 2 m: en menos de 1 s, `{"evento":1,"tipo":"inicio",...}` en el monitor y en MQTT, y un mensaje `foto` de unos KB.
5. Quédate 10 s: llegan fotos cada 2 s, como mucho 5 por evento. Sal del campo: 5 s después, el evento `fin` con su duración.
6. Abre `http://<ip de la placa>/`: pide usuario y clave; después muestra el estado y la última foto.
7. Cierra el interruptor (privado): el LED se apaga, `estado` dice `"privada":true` y aunque te pongas delante no hay eventos.
8. Publica `desarmar` en `libro/<id>/vigilancia/orden`: el LED se apaga y no hay eventos; `armar` lo devuelve.
9. Saca la microSD y mira `/eventos/AAAAMMDD/`: una foto por cada mensaje `foto`, con las zonas tapadas en negro.
10. Ejecuta `python -m vigilancia.receptor --host <broker>` desde `repo/python`: guarda las fotos en `fotos-75/` y resume los eventos.

## Debe verse
- Tiempo de inferencia (`ms_inferencia` en el estado): (pendiente de medir en placa). El README de esp-tflite-micro publica 54 ms en el S3 con ESP-NN.
- Tamaño de una foto JPEG de 320 × 240 en gris con calidad 80: (pendiente de medir en placa).
- Tiempo desde que entras en el campo hasta el aviso MQTT: (pendiente de medir en placa).
- Distancia máxima a la que detecta a una persona de pie: (pendiente de medir en placa).
