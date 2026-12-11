# PRUEBA — 16a-ws2812-rmt

## Material
- Una placa de las seis variantes. S2-Saola-1, S3-DevKitC-1, C3-DevKitM-1, C6-DevKitC-1 y H2-DevKitM-1 traen un LED RGB WS2812 en la placa: no hace falta cablear nada.
- Con el ESP32-DevKitC: una tira WS2812B de 8 LED, una fuente de 5 V, una resistencia de 330 Ω y, si puedes, un 74AHCT125 para pasar el dato a 5 V.

## Conexiones
| Tira WS2812B | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| DIN (con 330 Ω en serie) | 4 | 18 (LED de la placa) | 48 (LED de la placa) | 8 (LED de la placa) | 8 (LED de la placa) | 8 (LED de la placa) |
| 5V | fuente de 5 V | — | — | — | — | — |
| GND | GND común | — | — | — | — | — |

En el S3-DevKitC-1 v1.1 el LED está en GPIO38: cambia `PIN_DIN` si tu placa es esa versión. Con el LED de la placa, pon `NUM_LEDS = 1`.

## Pasos
1. `pio run -e esp32c3 -t upload` (cambia el entorno según tu placa).
2. `pio device monitor`.
3. Mira el LED o la tira durante 10 s.

## Debe verse
- En el monitor: `WS2812 en GPIO8, 1 LED, tick 125 ns` y, una vez por vuelta, `Imagen de 24 bits en … us` (para 8 LED, `Imagen de 192 bits`; tiempo pendiente de medir en placa).
- El LED recorre el arco iris con brillo bajo, sin parpadeos ni colores al azar.
