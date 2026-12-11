# Prueba en placa — 71b-flujo-sse

## Material
- Una placa con WiFi (ESP32, S2, S3, C3 o C6).
- Una clave de la API de un espacio de trabajo de pruebas, con límite de gasto.

## Conexiones
| Elemento | Conexión |
|---|---|
| USB | PC (alimentación y monitor serie) |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y rellénalo.
2. Graba y abre el monitor a 115 200 baudios.
3. Escribe «Explica en diez frases cómo funciona el bus CAN» y pulsa Intro.
4. Repite la misma pregunta con 71a y compara los tiempos.
5. Al terminar, borra `secretos.h`, revoca la clave y borra la flash.

## Debe verse
- `HTTP 200 (chunked)` si el servidor trocea la respuesta, y el texto apareciendo a trozos.
- La línea final con el tiempo hasta el primer trozo, el número de trozos, los bytes recibidos y los tokens (pendiente de medir en placa). El primer trozo debe llegar mucho antes que la respuesta completa de 71a.
