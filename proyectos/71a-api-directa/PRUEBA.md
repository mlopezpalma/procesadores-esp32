# Prueba en placa — 71a-api-directa

## Material
- Una placa con WiFi (ESP32, S2, S3, C3 o C6).
- Una clave de la API de un espacio de trabajo de pruebas, con límite de gasto.

## Conexiones
| Elemento | Conexión |
|---|---|
| USB | PC (alimentación y monitor serie) |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y rellena la WiFi y la clave.
2. Graba y abre el monitor a 115 200 baudios.
3. Escribe «¿Qué es el bus I2C?» y pulsa Intro.
4. Cambia la clave por otra inventada y repite.
5. Al terminar, borra `secretos.h`, revoca la clave en la consola y borra la flash (`pio run -t erase`).

## Debe verse
- `HTTP 200 en … ms · respuesta … B`, una respuesta de menos de 60 palabras y la línea de tokens de entrada y salida (tiempos y tamaños pendientes de medir en placa).
- Con la clave inventada, `HTTP 401` y el JSON de error `authentication_error`.
