# Prueba en placa — 68a-formas-int8

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2 y un cable USB de datos. Nada más.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 / H2 |
|---|---|---|---|
| — | sin conexiones | sin conexiones | sin conexiones |

## Pasos
1. Sube el programa con el entorno de tu placa y abre el monitor serie a 115 200 baudios.
2. Anota las líneas de la autoprueba: iguales, ±1, distintas, tiempos y arena.
3. Deja correr un minuto y comprueba que cada imagen se clasifica como la clase que «era».

## Debe verse
- `Autoprueba con 6 entradas exportadas por Python:` con `red_int8: 6 iguales, 0 a ±1, 0 distintas`.
- En TFLite Micro, 6 iguales o algunas «a ±1» (los núcleos optimizados de ESP-NN pueden redondear distinto); ninguna «distinta».
- Tiempo por inferencia y arena usada: (pendiente de medir en placa).
- Cada 2 s, `Imagen k: clase (p %); era clase`, con la clase acertada en las seis imágenes de prueba.
