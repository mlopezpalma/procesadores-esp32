# Prueba en placa — 79a-panel-domotico

## Material
- Waveshare ESP32-S3-Touch-LCD-4.3 (800 × 480, GT911, PSRAM octal), cable USB-C.
- Para el modo real: red WiFi de 2,4 GHz, Mosquitto en el PC o en la Raspberry Pi, Zigbee2MQTT con alguna luz (capítulo «Redes Zigbee») y el nodo de relés 79b. Sin ellos vale la casa simulada del PC: `cd repo/python && python -m panel78.casa_simulada --host <IP del broker>`.

## Conexiones
| Señal | GPIO |
|---|---|
| Pantalla RGB, táctil y expansor CH422G | internas (tabla del proyecto 36e) |
| Nada externo | — |

## Pasos
1. Sin `include/secretos.h`: sube el programa. Arriba a la derecha debe decir SIMULADO y la hora avanza un minuto por segundo.
2. Pestaña Luces: pulsa «Riego». Durante unos 300 ms se lee «esperando respuesta»; después el interruptor queda encendido.
3. Copia `secretos.ejemplo.h` como `secretos.h`, rellena la red, el broker y la zona horaria y vuelve a subir.
4. En el PC: `mosquitto_sub -v -t 'zigbee2mqtt/#' -t 'casa/#'`. Pulsa «Luz del salón»: debe salir `zigbee2mqtt/salon/lampara/set {"state":"ON","brightness":…}`.
5. Para la casa simulada (o desenchufa la luz) y pulsa otra vez: a los 3 s, «sin respuesta», y el interruptor no cambia.
6. Apaga el nodo 79b: a los pocos segundos de que el broker detecte la caída (keep alive), Riego y Ventilador salen «no disponible».
7. No toques la pantalla 2 minutos: la luz se apaga; al tocar vuelve.

## Debe verse
- En el monitor serie, al arrancar: `PSRAM libre: … B, SRAM interna libre: … B` (pendiente de medir en placa) y cada segundo `LVGL: … % del núcleo 1` (pendiente de medir en placa).
- En Gráficas, la curva del día se va llenando: un punto cada 5 minutos de hora real (cada 5 s en modo simulado).
- Con la pantalla quieta, el monitor de rendimiento de la esquina marca casi 0 % de CPU.
