# Prueba en placa — 32b-puente-udp

## Material
- Una placa ESP32, S2, S3, C3 o C6.
- Un PC con Python 3 en la misma red; para RViz, Ubuntu 24.04 con ROS 2 Jazzy.
- `include/secretos.h` con la WiFi y la IP del PC (copia `secretos.ejemplo.h`).

## Conexiones
| Dato | Valor |
|---|---|
| Placa → PC | UDP, puerto 8888 del PC |
| PC → placa | UDP, puerto 8889 de la placa |
| IP de la placa | la escribe el monitor serie al arrancar |

## Pasos
1. Sube el programa y apunta la IP de la placa.
2. Sin ROS, comprueba que llegan los datos: `nc -ul 8888` en Linux debe mostrar líneas `o …` e `i …`.
3. Con ROS 2: `source /opt/ros/jazzy/setup.bash` y, desde `repo/python`, `python -m robot.puente_ros --placa <IP de la placa>`.
4. `ros2 topic hz /odom`, `ros2 run teleop_twist_keyboard teleop_twist_keyboard` y `rviz2` como en 32a.
5. Cierra el puente con el robot «avanzando»: la pose debe dejar de cambiar a los 0,5 s.

## Debe verse
- Líneas `o` a 20 Hz e `i` a 50 Hz en el PC.
- `/puente_esp32` en `ros2 node list`; `/odom` a unos 20 Hz: (pendiente de medir en placa).
- La trayectoria en RViz siguiendo al teclado.

**Seguridad:** la orden caduca a los 500 ms; con un robot real, ruedas en el aire la primera vez.
