# Prueba en placa — 32a-micro-ros-nodo

## Material
- Una placa ESP32, S3, C3 o C6 (WiFi) o un H2 (serie, con cable USB).
- Un PC con Ubuntu 24.04, ROS 2 Jazzy (`ros-jazzy-desktop` y `ros-jazzy-teleop-twist-keyboard`) y Docker, en la misma red.
- `include/secretos.h` con la WiFi y la IP del PC (copia `secretos.ejemplo.h`).
- La primera compilación necesita red, `git` y `cmake`, y tarda de 2 a 3 minutos por entorno.

## Conexiones
| Placa | Transporte | Agente en el PC |
|---|---|---|
| ESP32, S3, C3, C6 | WiFi, UDP al puerto 8888 del PC | `docker run -it --rm --net=host microros/micro-ros-agent:jazzy udp4 --port 8888` |
| H2 | serie por USB a 921 600 baudios | `docker run -it --rm -v /dev:/dev --privileged --net=host microros/micro-ros-agent:jazzy serial --dev /dev/ttyUSB0 -b 921600` |

## Pasos
1. Abre el UDP 8888 en el cortafuegos del PC (`sudo ufw allow 8888/udp`) y arranca el agente.
2. Sube el programa y reinicia la placa. El agente debe mostrar la sesión y el nodo.
3. En otra terminal, con `source /opt/ros/jazzy/setup.bash`: `ros2 node list`, `ros2 topic hz /odom` y `ros2 topic echo /imu --once`.
4. Desde `repo/python`: `python -m robot.puente_ros --solo-tf`.
5. `ros2 run teleop_twist_keyboard teleop_twist_keyboard` y, en otra terminal, `rviz2` con marco fijo `odom` y las vistas Odometry (`/odom`) y TF.
6. Para el agente unos segundos y vuelve a arrancarlo: la placa debe reconectarse sola.

## Debe verse
- `/robot_esp32` en la lista de nodos.
- `/odom` a unos 20 Hz e `/imu` a unos 50 Hz: (pendiente de medir en placa).
- En RViz, la trayectoria del robot simulado siguiendo el teclado; se para a los 0,5 s de soltar la tecla.
- Reconexión tras reiniciar el agente: (pendiente de medir en placa).

**Seguridad:** sin motores no hay riesgo; con un robot de verdad, la orden caduca a los 500 ms, pero prueba primero con las ruedas en el aire.
