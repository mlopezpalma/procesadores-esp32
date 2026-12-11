"""Puente UDP ↔ ROS 2 para el robot del capítulo 29 (capítulo 32).

El ESP32 (proyecto 32b) no ejecuta ROS: manda líneas de texto por UDP y
este nodo de Python (rclpy) las traduce a mensajes de ROS 2.

    ESP32 → PC (puerto 8888 del PC):
        o T X Y TH V W              odometría: ms, m, m, rad, m/s, rad/s
        i T AX AY AZ GX GY GZ       IMU: ms, m/s², rad/s
    PC → ESP32 (puerto 8889 de la placa):
        c V W                       cmd_vel: m/s y rad/s

Temas de ROS 2: publica /odom (nav_msgs/Odometry), /imu (sensor_msgs/Imu) y
la transformación odom → base_link; se suscribe a /cmd_vel
(geometry_msgs/Twist). Es lo mismo que hace el nodo micro-ROS de 32a, pero
con el ROS en el PC.

La lógica (analizar líneas, cuaternión, mensajes) no depende de rclpy y se
prueba sin ROS instalado. El nodo solo se crea si rclpy está disponible.

Uso, con ROS 2 cargado (source /opt/ros/jazzy/setup.bash):
    python -m robot.puente_ros --placa 192.168.1.50     # montaje 32b
    python -m robot.puente_ros --solo-tf                # montaje 32a
"""
from __future__ import annotations

import argparse
import math
import socket
import sys
from dataclasses import dataclass

PUERTO_PC = 8888
PUERTO_PLACA = 8889


@dataclass
class Odom:
    t_ms: int
    x: float
    y: float
    th: float
    v: float
    w: float


@dataclass
class Imu:
    t_ms: int
    acel: tuple[float, float, float]
    giro: tuple[float, float, float]


def analizar(linea: str) -> Odom | Imu | None:
    """Convierte una línea de la placa en un objeto; None si no se entiende."""
    partes = linea.strip().split()
    try:
        if partes and partes[0] == "o" and len(partes) == 7:
            n = [float(v) for v in partes[1:]]
            return Odom(int(n[0]), *n[1:])
        if partes and partes[0] == "i" and len(partes) == 8:
            n = [float(v) for v in partes[1:]]
            return Imu(int(n[0]), tuple(n[1:4]), tuple(n[4:7]))
    except ValueError:
        return None
    return None


def orden_cmd_vel(v: float, w: float, v_max: float = 0.5, w_max: float = 4.0) -> bytes:
    """Línea «c V W» para la placa, con los límites aplicados aquí también."""
    v = max(-v_max, min(v_max, v))
    w = max(-w_max, min(w_max, w))
    return f"c {v:.3f} {w:.3f}\n".encode()


def cuaternion_guinada(th: float) -> tuple[float, float, float, float]:
    """(x, y, z, w) de un giro th alrededor de z: (0, 0, sin(th/2), cos(th/2))."""
    return 0.0, 0.0, math.sin(th / 2), math.cos(th / 2)


def covarianza_diagonal(valores: tuple[float, ...]) -> list[float]:
    """Matriz 6×6 en fila (36 números) con `valores` en la diagonal (x, y, z, rx, ry, rz)."""
    c = [0.0] * 36
    for i, v in enumerate(valores):
        c[i * 6 + i] = v
    return c


def crear_nodo(placa: str, puerto_pc: int = PUERTO_PC, puerto_placa: int = PUERTO_PLACA):
    """Crea el nodo de ROS 2. Importa rclpy aquí para que el resto del módulo
    funcione (y se pruebe) sin ROS."""
    import rclpy  # noqa: F401  (lo inicializa quien llama)
    from geometry_msgs.msg import TransformStamped, Twist
    from nav_msgs.msg import Odometry
    from rclpy.node import Node
    from sensor_msgs.msg import Imu as ImuMsg
    from tf2_ros import TransformBroadcaster

    class NodoPuente(Node):
        def __init__(self):
            super().__init__("puente_esp32")
            self.pub_odom = self.create_publisher(Odometry, "odom", 10)
            self.pub_imu = self.create_publisher(ImuMsg, "imu", 10)
            self.tf = TransformBroadcaster(self)
            self.create_subscription(Twist, "cmd_vel", self.al_recibir_cmd, 10)
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.bind(("0.0.0.0", puerto_pc))
            self.sock.setblocking(False)
            self.destino = (placa, puerto_placa)
            self.create_timer(0.005, self.leer_udp)        # 200 Hz

        def al_recibir_cmd(self, msg) -> None:
            self.sock.sendto(orden_cmd_vel(msg.linear.x, msg.angular.z), self.destino)

        def leer_udp(self) -> None:
            while True:
                try:
                    datos, _ = self.sock.recvfrom(256)
                except BlockingIOError:
                    return
                for linea in datos.decode(errors="replace").splitlines():
                    m = analizar(linea)
                    if isinstance(m, Odom):
                        self.publicar_odom(m)
                    elif isinstance(m, Imu):
                        self.publicar_imu(m)

        def publicar_odom(self, m: Odom) -> None:
            ahora = self.get_clock().now().to_msg()
            qx, qy, qz, qw = cuaternion_guinada(m.th)
            o = Odometry()
            o.header.stamp = ahora
            o.header.frame_id = "odom"
            o.child_frame_id = "base_link"
            o.pose.pose.position.x, o.pose.pose.position.y = m.x, m.y
            q = o.pose.pose.orientation
            q.x, q.y, q.z, q.w = qx, qy, qz, qw
            o.pose.covariance = covarianza_diagonal((1e-3, 1e-3, 1e6, 1e6, 1e6, 1e-2))
            o.twist.twist.linear.x = m.v
            o.twist.twist.angular.z = m.w
            self.pub_odom.publish(o)
            t = TransformStamped()
            t.header.stamp = ahora
            t.header.frame_id = "odom"
            t.child_frame_id = "base_link"
            t.transform.translation.x, t.transform.translation.y = m.x, m.y
            r = t.transform.rotation
            r.x, r.y, r.z, r.w = qx, qy, qz, qw
            self.tf.sendTransform(t)

        def publicar_imu(self, m: Imu) -> None:
            i = ImuMsg()
            i.header.stamp = self.get_clock().now().to_msg()
            i.header.frame_id = "imu_link"
            i.orientation_covariance[0] = -1.0     # la placa no manda orientación
            a, g = i.linear_acceleration, i.angular_velocity
            a.x, a.y, a.z = m.acel
            g.x, g.y, g.z = m.giro
            self.pub_imu.publish(i)

    return NodoPuente()


def crear_nodo_odom_a_tf():
    """Nodo para el montaje con micro-ROS (32a): la placa publica /odom pero
    no /tf; este nodo repite cada /odom como la transformación odom → base_link
    para que RViz pueda dibujar el robot en el marco «odom»."""
    from geometry_msgs.msg import TransformStamped
    from nav_msgs.msg import Odometry
    from rclpy.node import Node
    from tf2_ros import TransformBroadcaster

    class OdomATf(Node):
        def __init__(self):
            super().__init__("odom_a_tf")
            self.tf = TransformBroadcaster(self)
            self.create_subscription(Odometry, "odom", self.al_recibir, 10)

        def al_recibir(self, o) -> None:
            t = TransformStamped()
            t.header.stamp = o.header.stamp
            t.header.frame_id = o.header.frame_id
            t.child_frame_id = o.child_frame_id
            p = o.pose.pose.position
            t.transform.translation.x, t.transform.translation.y = p.x, p.y
            t.transform.rotation = o.pose.pose.orientation
            self.tf.sendTransform(t)

    return OdomATf()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Puente UDP ↔ ROS 2 para el robot del ESP32")
    ap.add_argument("--placa", help="dirección IP del ESP32 (montaje 32b)")
    ap.add_argument("--solo-tf", action="store_true",
                    help="montaje 32a: solo repite /odom como /tf")
    a = ap.parse_args(argv)
    if not a.solo_tf and not a.placa:
        ap.error("hace falta --placa o --solo-tf")
    try:
        import rclpy
    except ImportError:
        print("rclpy no está disponible: carga ROS 2 (source /opt/ros/<distro>/setup.bash)")
        return 1
    rclpy.init()
    nodo = crear_nodo_odom_a_tf() if a.solo_tf else crear_nodo(a.placa)
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.shutdown()
    return 0


if __name__ == "__main__":
    sys.exit(main())
