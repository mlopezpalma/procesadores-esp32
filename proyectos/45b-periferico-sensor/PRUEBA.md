# PRUEBA — 45b-periferico-sensor

## Material
- Placa ESP32, S3, C3, C6 o H2.
- LED con resistencia de 330 Ω y módulo de relé de 3,3 V (o un segundo LED).
- Móvil con nRF Connect o LightBlue; opcionalmente un PC con Bluetooth y Python (bleak 3.1.0) o Chrome.

## Conexiones
| Señal | ESP32 / C6 | S3 / C3 | H2 |
|---|---|---|---|
| LED (ánodo, con 330 Ω) | GPIO 18 | GPIO 4 | GPIO 10 |
| Relé (IN) | GPIO 19 | GPIO 5 | GPIO 11 |
| GND | GND | GND | GND |

## Pasos
1. Graba con `pio run -e <entorno> -t upload` y abre el monitor.
2. En nRF Connect, escanea, busca «Fabrica-45b» y conecta.
3. Abre el servicio `E0E50001-…`, pulsa la triple flecha de la característica `…0002` (notificaciones).
4. Escribe `01` y `00` en `…0003` (LED) y en `…0004` (relé). Prueba también a escribir `02`.
5. Desde `repo/python`: `python -m ble sensor --segundos 10 --led 1`.
6. Abre `repo/web/ble/index.html` con `python -m http.server` en `http://localhost:8000` desde Chrome y pulsa «Conectar».

## Debe verse
- Monitor: `Conectado …: intervalo …`, `MTU acordada: …`, `CCCD de temperatura = 1` y luego `Nuevos parámetros: 30,00…50,00 ms` (si el móvil acepta).
- En el móvil, la temperatura cambia cada segundo; el valor es int16 en centésimas (por ejemplo `0x0A3C` = 26,20 °C).
- El LED y el relé obedecen; `02` da `Escritura rechazada`.
- Python imprime una lista de temperaturas; la página web muestra la temperatura y los botones funcionan.
