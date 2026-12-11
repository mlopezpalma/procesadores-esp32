# Prueba en placa — 43b-cola-littlefs

## Material
- Una placa ESP32, S2, S3, C3 o C6 (flash de 4 MB con partición LittleFS: la predeterminada sirve).
- Mosquitto en el PC y un router WiFi que puedas apagar.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Ninguna | — | — | — | — | — |

## Pasos
1. Crea `include/secretos.h`, sube el programa y en el PC ejecuta `mosquitto_sub -t 'libro/+/temperatura' -v`.
2. Con todo conectado, mira un minuto: «pendientes» debe estar en 0 o 1.
3. Apaga el router 2 minutos y vuelve a encenderlo.
4. Repite apagando el router y, con él apagado, quita la alimentación de la placa a mitad de un periodo. Vuelve a dar alimentación y enciende el router.

## Debe verse
- Paso 3: `SIN RED | pendientes` crece en unos 5 por cada 10 s; al volver la red baja a 0 y `mosquitto_sub` muestra los mensajes con `"n"` consecutivo, sin huecos ni desorden.
- Paso 4: al arrancar, `Cola: N pendientes`, y luego llegan todas las medidas guardadas antes del corte en orden. Puede repetirse la última si el PUBACK se perdió con el apagón: se detecta por `"n"` repetido.
- Mensajes por segundo al vaciar la cola tras el corte: (pendiente de medir en placa).
