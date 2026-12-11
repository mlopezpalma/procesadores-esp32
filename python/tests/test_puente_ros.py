"""Pruebas del puente UDP ↔ ROS 2 del capítulo 32, sin ROS instalado.

  1. Las líneas de la placa se analizan bien y las malas se descartan.
  2. El cuaternión de guiñada es unitario y da el ángulo de vuelta.
  3. La orden cmd_vel se limita y se formatea como la espera 32b.
  4. Ida y vuelta por UDP en este PC con una «placa» falsa.
  5. El nodo, con una capa de ROS 2 falsa (rclpy y mensajes simulados en
     sys.modules), publica /odom, /imu y la transformación, y reenvía
     /cmd_vel a la placa; el nodo auxiliar de 32a repite /odom como /tf.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import math
import socket
import sys
import time
import types
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from robot import puente_ros as pr  # noqa: E402


def test_analizar_lineas():
    o = pr.analizar("o 1234 0.5000 -0.2500 1.5708 0.200 0.100")
    assert isinstance(o, pr.Odom) and o.t_ms == 1234 and o.y == -0.25 and o.w == 0.1
    i = pr.analizar("i 20 0 0.020 9.810 0 0 0.100")
    assert isinstance(i, pr.Imu) and i.acel[2] == pytest.approx(9.81) and i.giro[2] == 0.1
    for mala in ("", "o 1 2", "x 1 2 3", "o a b c d e f", "i 1 2 3 4 5 6"):
        assert pr.analizar(mala) is None


@pytest.mark.parametrize("th", [0.0, 0.7, -2.5, math.pi])
def test_cuaternion_guinada(th):
    x, y, z, w = pr.cuaternion_guinada(th)
    assert x == 0 and y == 0 and math.hypot(z, w) == pytest.approx(1.0)
    assert 2 * math.atan2(z, w) == pytest.approx(th)


def test_orden_cmd_vel_limitada():
    assert pr.orden_cmd_vel(0.2, -1.0) == b"c 0.200 -1.000\n"
    assert pr.orden_cmd_vel(3.0, 9.0) == b"c 0.500 4.000\n"
    c = pr.covarianza_diagonal((1, 2, 3, 4, 5, 6))
    assert len(c) == 36 and c[0] == 1 and c[35] == 6 and sum(c) == 21


def test_udp_ida_y_vuelta():
    pc = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    pc.bind(("127.0.0.1", 0))
    placa = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    placa.bind(("127.0.0.1", 0))
    pc.settimeout(2)
    placa.settimeout(2)
    placa.sendto(b"o 50 0.1 0.0 0.0 0.2 0.0\n", pc.getsockname())
    datos, origen = pc.recvfrom(256)
    assert isinstance(pr.analizar(datos.decode()), pr.Odom)
    pc.sendto(pr.orden_cmd_vel(0.1, 0.5), origen)
    assert placa.recvfrom(256)[0] == b"c 0.100 0.500\n"
    pc.close()
    placa.close()


# ---------------------------------------------------------------------------
# Capa de ROS 2 falsa: lo justo para que crear_nodo() funcione
# ---------------------------------------------------------------------------

class _Msg(types.SimpleNamespace):
    """Mensaje cuyos campos anidados se crean al pedirlos."""
    def __getattr__(self, nombre):
        if nombre.startswith("__"):
            raise AttributeError(nombre)
        hijo = _Msg()
        setattr(self, nombre, hijo)
        return hijo


def _tipo(nombre, **listas):
    def init(self):
        for k, n in listas.items():
            setattr(self, k, [0.0] * n)
    return type(nombre, (_Msg,), {"__init__": init})


class _Publicador:
    def __init__(self):
        self.mensajes = []

    def publish(self, m):
        self.mensajes.append(m)


class _Nodo:
    def __init__(self, nombre):
        self.nombre, self.pubs, self.subs, self.timers = nombre, {}, {}, []

    def create_publisher(self, tipo, tema, qos):
        self.pubs[tema] = _Publicador()
        return self.pubs[tema]

    def create_subscription(self, tipo, tema, cb, qos):
        self.subs[tema] = cb

    def create_timer(self, periodo, cb):
        self.timers.append(cb)

    def get_clock(self):
        reloj = types.SimpleNamespace(to_msg=lambda: (1, 2))
        return types.SimpleNamespace(now=lambda: reloj)


class _Difusor:
    enviados: list = []

    def __init__(self, nodo):
        pass

    def sendTransform(self, t):
        _Difusor.enviados.append(t)


@pytest.fixture
def ros_falso(monkeypatch):
    mods = {
        "rclpy": types.ModuleType("rclpy"),
        "rclpy.node": types.SimpleNamespace(Node=_Nodo),
        "geometry_msgs.msg": types.SimpleNamespace(TransformStamped=_tipo("T"), Twist=_tipo("Tw")),
        "nav_msgs.msg": types.SimpleNamespace(Odometry=_tipo("O")),
        "sensor_msgs.msg": types.SimpleNamespace(Imu=_tipo("I", orientation_covariance=9)),
        "tf2_ros": types.SimpleNamespace(TransformBroadcaster=_Difusor),
    }
    for nombre, mod in mods.items():
        monkeypatch.setitem(sys.modules, nombre, mod)
    _Difusor.enviados = []
    return mods


def test_nodo_con_ros_falso(ros_falso):
    placa = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    placa.bind(("127.0.0.1", 0))
    placa.settimeout(2)
    nodo = pr.crear_nodo("127.0.0.1", puerto_pc=0, puerto_placa=placa.getsockname()[1])
    try:
        assert set(nodo.pubs) == {"odom", "imu"} and "cmd_vel" in nodo.subs
        destino = nodo.sock.getsockname()
        placa.sendto(b"o 50 1.0 2.0 1.5708 0.2 0.1\ni 50 0 0 9.81 0 0 0.1\n", ("127.0.0.1", destino[1]))
        for _ in range(100):           # el temporizador del nodo lee el UDP
            nodo.leer_udp()
            if nodo.pubs["odom"].mensajes and nodo.pubs["imu"].mensajes:
                break
            time.sleep(0.01)
        o = nodo.pubs["odom"].mensajes[0]
        assert o.header.frame_id == "odom" and o.child_frame_id == "base_link"
        assert o.pose.pose.position.x == 1.0 and o.twist.twist.angular.z == 0.1
        assert o.pose.pose.orientation.z == pytest.approx(math.sin(0.7854), abs=1e-4)
        assert _Difusor.enviados[0].child_frame_id == "base_link"
        imu = nodo.pubs["imu"].mensajes[0]
        assert imu.linear_acceleration.z == pytest.approx(9.81) and imu.orientation_covariance[0] == -1
        cmd = _Msg()
        cmd.linear.x, cmd.angular.z = 0.15, -0.3
        nodo.subs["cmd_vel"](cmd)
        assert placa.recvfrom(256)[0] == b"c 0.150 -0.300\n"
    finally:
        nodo.sock.close()
        placa.close()


def test_nodo_odom_a_tf(ros_falso):
    nodo = pr.crear_nodo_odom_a_tf()
    o = _Msg()
    o.header.stamp, o.header.frame_id, o.child_frame_id = (5, 0), "odom", "base_link"
    o.pose.pose.position.x, o.pose.pose.position.y = 0.4, -0.2
    o.pose.pose.orientation = (0, 0, 0.1, 0.995)
    nodo.subs["odom"](o)
    t = _Difusor.enviados[-1]
    assert t.child_frame_id == "base_link" and t.transform.translation.x == 0.4
    assert t.transform.rotation == (0, 0, 0.1, 0.995)
