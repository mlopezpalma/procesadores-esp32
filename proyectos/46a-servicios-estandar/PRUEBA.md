# PRUEBA — 46a-servicios-estandar

## Material
- Placa con BLE; móvil con nRF Connect (o nRF Toolbox) y, si tienes, un reloj o aplicación deportiva que lea pulsómetros BLE.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | solo USB |

## Pasos
1. Graba y abre el monitor.
2. En nRF Connect, conecta con «Fabrica-46a» y activa las notificaciones de Heart Rate Measurement, Battery Level, Temperature y Humidity.
3. En nRF Toolbox → HRM, elige «Fabrica-46a».

## Debe verse
- nRF Connect muestra los nombres estándar («Heart Rate», «Battery Level»…) y los valores ya interpretados: pulso entre 55 y 85 ppm con RR, batería en %, temperatura en °C y humedad en %.
- nRF Toolbox dibuja la gráfica del pulso.
- La batería baja un 1 % por minuto.
