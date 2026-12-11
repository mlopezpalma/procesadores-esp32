# Prueba en placa — 77a-registrador-nodo y 77b-registrador-pasarela

## Material
- Pasarela: cualquier placa con WiFi (ESP32, S2, S3, C3 o C6) alimentada por USB.
- Nodo: ESP32-C3 DevKitM con ICM-42688-P, LiPo de 1000 mAh con regulador de 3,3 V de bajo consumo, divisor de 1 MΩ + 1 MΩ con 100 nF.
- Un motor pequeño o un ventilador de PC (la «máquina») y cinta de doble cara para pegar el sensor.
- La base de servicios de `infra/registrador` (Mosquitto, InfluxDB, Telegraf y Grafana) o, al menos, Mosquitto.
- Para medir el consumo: un medidor de corriente con rango de µA (por ejemplo, un multímetro en serie o un medidor tipo Power Profiler).

## Conexiones
| ICM-42688-P / batería | ESP32-C3 |
|---|---|
| VCC | 3V3 |
| GND y AD0 | GND |
| SDA | GPIO6 |
| SCL | GPIO7 |
| INT1 | GPIO4 |
| Punto medio del divisor (VBAT/2) | GPIO3 |

## Pasos
1. Sube 77b con `include/secretos.h` y anota la MAC que escribe por el monitor serie y el canal del router.
2. Pon esa MAC en `include/secretos.h` del nodo 77a y súbelo.
3. `mosquitto_sub -t 'libro/registrador/#' -v`: `pasarela/disponible online`.
4. Con la máquina sana en marcha, espera una hora: un `latido` con `"clase":"latido"`; ningún evento más.
5. Pega un trozo de cinta descentrado en el ventilador (desequilibrio) o frena el eje con el dedo: a los 2 min, `"clase":"anomalia"` y `estado anomalia` retenido.
6. Quita la causa: a los 3 min, `"clase":"normal"`.
7. Apaga la pasarela 1 min y vuelve a encenderla: los nodos reenvían el evento que no tuvo ACK y `perdidos` lo dice si alguno se perdió.
8. Desconecta el nodo 2 h: `estado sin_noticias`.
9. Abre `web/registrador/` (servida por `python -m http.server` desde `repo/web`) y el panel de Grafana importado de `infra/registrador/grafana/registrador.json`.

## Debe verse
- Tiempo despierto por ciclo (`activo_ms`): (pendiente de medir en placa).
- Corriente media del nodo con periodo de 60 s: (pendiente de medir en placa); la calculada está en el capítulo.
- RSSI de los eventos a 10 m de la pasarela: (pendiente de medir en placa).
