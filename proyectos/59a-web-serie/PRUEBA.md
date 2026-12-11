# PRUEBA — 59a La placa por Web Serial

## Material
Placa ESP32, S2, S3, C3, C6 o H2; potenciómetro de 10 kΩ; LED con 330 Ω; PC con Chrome o Edge.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| Cursor del potenciómetro | GPIO34 | GPIO1 | GPIO1 | GPIO3 | GPIO3 | GPIO1 |
| Ánodo del LED (330 Ω en serie) | GPIO18 | GPIO18 | GPIO18 | GPIO7 | GPIO18 | GPIO10 |
| Extremos del potenciómetro | 3V3 y GND | ídem | ídem | ídem | ídem | ídem |

## Pasos
1. `pio run -e <entorno> -t upload` y cierra el monitor serie (el puerto solo lo puede abrir un programa).
2. Desde `repo/web`: `python -m http.server`; abre `http://localhost:8000/serie/`.
3. Pulsa «Abrir puerto» y elige la placa en la lista del navegador.
4. Gira el potenciómetro; marca y desmarca «LED»; pon 500 en el periodo.

## Debe verse
- La línea de información con el chip y «periodo 100 ms».
- La tensión cambia al girar (de unos 0 V a unos 3,1 V) y la gráfica la sigue.
- El LED obedece a la casilla; con 500 ms las medidas llegan cinco veces más despacio.
- Si desenchufas la placa: «Placa desconectada.».
