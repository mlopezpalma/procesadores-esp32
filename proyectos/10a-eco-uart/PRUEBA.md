# Prueba en placa — 10a-eco-uart

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2 y su cable USB.
- Dos cables dupont hembra-hembra (uno en las placas de dos UART).
- Opcional: analizador lógico de 8 canales y PulseView.

## Conexiones
| Puente | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX1 → RX2 | GPIO27 → GPIO32 | — | GPIO5 → GPIO16 | — | — | — |
| TX2 → RX1 | GPIO33 → GPIO26 | — | GPIO17 → GPIO4 | — | — | — |
| TX1 → RX1 (bucle) | — | GPIO17 → GPIO18 | — | GPIO5 → GPIO4 | GPIO7 → GPIO6 | GPIO11 → GPIO10 |

## Pasos
1. Pon los puentes de la tabla para tu placa.
2. `pio run -e <entorno> -t upload -t monitor` (entornos: esp32, esp32s2, esp32s3, esp32c3, esp32c6, esp32h2).
3. Mira una línea por segundo en el monitor.
4. Quita un puente: el eco debe desaparecer.
5. En ESP32 o S3, escribe `9600` en el monitor y pulsa Intro: UART1 cambia de baudios y UART2 no.

## Debe verse
```
Eco UART1 -> UART2 -> UART1
Baudios pedidos 115200, reales 115201
enviado: hola 3  recibido: HOLA 3  (6 B, … µs)  errores trama/paridad: 0/0
```
- En S2, C3, C6 y H2 el texto recibido es igual al enviado (no hay mayúsculas, porque no hay segunda UART).
- Sin puente: `recibido:` vacío.
- Tras escribir `9600` (ESP32/S3): basura o nada en `recibido` y el contador de errores de trama sube.
- El tiempo de ida y vuelta queda (pendiente de medir en placa).
