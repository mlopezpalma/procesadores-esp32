# PRUEBA — 63a La placa habla con la API HTTP de Node-RED

## Material
Placa ESP32, S2, S3, C3 o C6; LED con 330 Ω (o módulo de relé); Node-RED 5.0.10 con los flujos `node-red/63-panel.json` y `node-red/63-api-placas.json` (carpeta `infra/node-red`).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ánodo del LED (330 Ω en serie) | GPIO18 | GPIO18 | GPIO18 | GPIO7 | GPIO18 |

## Pasos
1. Crea `include/secretos.h` con la WiFi y `NODERED_URL` (`http://<equipo>:1880`); sube el programa y abre el monitor serie.
2. Apunta el identificador que imprime la placa (`Placa a1b2c3`) y ponlo en la variable `PLACA` de la pestaña «Panel» de Node-RED.
3. `mosquitto_sub -t 'libro/#' -v` en el PC.
4. En el panel (`http://<equipo>:1880/dashboard`), mueve el interruptor del relé.

## Debe verse
- En el monitor, cada 10 s: `medida N: 204 (bien N, mal 0)`.
- En `mosquitto_sub`: `libro/a1b2c3/temperatura {"temp":…,"n":…,"rssi":…}`, publicada por Node-RED.
- La placa en el indicador y la gráfica del panel, como si fuera un 59b.
- Antes de 5 s tras mover el interruptor: `orden: ON` en el monitor y el LED encendido.
- Con Node-RED parado: `medida N: -1`, y la placa sigue intentándolo sin bloquearse más de 2 s por petición.
