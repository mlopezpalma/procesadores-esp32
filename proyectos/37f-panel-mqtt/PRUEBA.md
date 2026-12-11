# Prueba en placa — 37f-panel-mqtt

## Material
- CYD o ESP32-S3 con módulo ILI9341 + XPT2046 (como 37a).
- Para el modo real: red WiFi de 2,4 GHz y un broker Mosquitto en el PC (capítulo de MQTT).

## Conexiones
| Señal | CYD | S3 |
|---|---|---|
| Pantalla y táctil | internas | las de `36a-cyd-resistiva/PRUEBA.md` |

## Pasos
1. Sin `include/secretos.h`: sube el programa. Debe decir SIMULADO; los interruptores obedecen y la temperatura oscila.
2. Copia `secretos.ejemplo.h` como `secretos.h`, rellena la red y la IP del broker y vuelve a subir.
3. En el PC: `mosquitto_sub -v -t 'casa/#'` y pulsa un interruptor: debe salir `casa/salon/luz/set ON`.
4. Contesta tú como si fueras la luz: `mosquitto_pub -r -t casa/salon/luz/estado -m ON`. Solo entonces el interruptor queda encendido.
5. `mosquitto_pub -t casa/salon/temperatura -m 23.4`: la etiqueta y la gráfica cambian.

## Debe verse
- «MQTT conectado» abajo a la derecha.
- Un interruptor que no recibe `…/estado` vuelve a su posición: el panel no muestra lo que no ha pasado.
