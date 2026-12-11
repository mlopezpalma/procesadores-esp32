"""Capítulo 32 — números calculados: tamaño de los mensajes de ROS 2 y caudal por WiFi y por serie.

Hipótesis: serialización CDR (little endian) de ROS 2, con cada campo alineado a su tamaño
(los double a 8 bytes contados desde el principio del mensaje) y cadenas como entero de 4 bytes
+ texto + '\\0'. Se cuenta solo la carga útil del mensaje: la cabecera del protocolo XRCE-DDS y la de
UDP/IP añaden unas decenas de bytes más. MTU de micro-ROS: 512 bytes (UXR_CONFIG_*_TRANSPORT_MTU en
uxr/client/config.h de la biblioteca compilada para este libro). UART 8N1: 10 bits por byte.
Imprime un único JSON {clave: texto ya formateado}.
"""
import json


def es(x, dec=1):
    return f"{x:.{dec}f}".replace(".", ",").replace("-", "−")


class Cdr:
    def __init__(self):
        self.n = 4                  # encabezado de encapsulación CDR

    def campo(self, tam, cuantos=1):
        al = tam
        self.n += (-(self.n - 4)) % al
        self.n += tam * cuantos

    def texto(self, s):
        self.campo(4)
        self.n += len(s) + 1


def cabecera(c, marco):
    c.campo(4, 2)                   # stamp: sec (int32) y nanosec (uint32)
    c.texto(marco)


def odometria():
    c = Cdr()
    cabecera(c, "odom")
    c.texto("base_link")
    c.campo(8, 7)                   # pose: posición (3) y cuaternión (4)
    c.campo(8, 36)                  # covarianza 6×6
    c.campo(8, 6)                   # twist: lineal (3) y angular (3)
    c.campo(8, 36)
    return c.n


def imu():
    c = Cdr()
    cabecera(c, "imu_link")
    c.campo(8, 4)
    c.campo(8, 9)
    c.campo(8, 3)
    c.campo(8, 9)
    c.campo(8, 3)
    c.campo(8, 9)
    return c.n


def twist():
    c = Cdr()
    c.campo(8, 6)
    return c.n


r = {}
o, i, t = odometria(), imu(), twist()
r["b_odom"] = f"≈ {o} bytes"
r["b_imu"] = f"≈ {i} bytes"
r["b_twist"] = f"≈ {t} bytes"
r["b_cov"] = f"{2 * 36 * 8} bytes"
caudal = o * 20 + i * 50
r["caudal"] = f"≈ {es(caudal / 1000, 1)} kB/s"
r["caudal_bits"] = f"≈ {es(caudal * 8 / 1000, 0)} kbit/s"
for baud in (115200, 921600):
    cap = baud / 10
    r[f"uart_{baud}"] = f"{es(cap / 1000, 2)} kB/s"
    r[f"uso_{baud}"] = f"≈ {es(caudal / cap * 100, 0)} %"
r["mtu"] = "512 bytes"
r["frag_odom"] = str(-(-o // 512))
linea_o = len("o 123456 1.2345 -0.6789 3.1416 0.200 -1.000\n")
linea_i = len("i 123456 0 0.020 9.810 0 0 0.100\n")
r["udp_o"] = f"{linea_o} bytes"
r["udp_i"] = f"{linea_i} bytes"
r["udp_caudal"] = f"≈ {es((linea_o * 20 + linea_i * 50) / 1000, 1)} kB/s"
# --- Ejercicios -------------------------------------------------------------------------------
import math  # noqa: E402
import sys  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "python"))
from robot.diferencial import ROBOT_EJEMPLO, limitar_ruedas  # noqa: E402
from robot.simulador import sigmas_teoricas  # noqa: E402

r["e1_z"] = es(math.sin(math.pi / 4), 4)
r["e2_uso"] = f"≈ {es(o * 50 / 23040 * 100, 0)} %"
r["e2_uso_min"] = f"≈ {es(150 * 50 / 23040 * 100, 0)} %"
r["e3_imu_paq"] = str(-(-i // 512))
r["e4_udp"] = f"{linea_o * 20 + linea_i * 50} B/s"
r["e4_uros"] = f"{o * 20 + i * 50} B/s"
r["e4_ratio"] = f"≈ {es((o * 20 + i * 50) / (linea_o * 20 + linea_i * 50), 0)}"
r["e5_d"] = f"{es(0.3 * 0.5, 2)} m"
r["e5_ang"] = f"{es(1.5 * 0.5, 2)} rad"
r["e5_ang_g"] = f"≈ {es(math.degrees(0.75), 0)}°"
r["e5_R"] = f"{es(0.3 / 1.5, 1)} m"
v6, w6 = limitar_ruedas(1.0, 2.0)
r["e6_v"] = f"≈ {es(v6, 3)} m/s"
r["e6_w"] = f"≈ {es(w6, 3)} rad/s"
# 8. Las mismas desviaciones que imprime cap29.py (ale_y, ale_th: L = 4 m, k = 0,002),
# redondeadas como allí (0,1 cm y 0,1°) para que el enunciado y la solución casen.
s8 = sigmas_teoricas(4.0, 0.002, ROBOT_EJEMPLO.via)
sy8 = round(s8["y"] * 100, 1) / 100
sth8 = math.radians(round(math.degrees(s8["th"]), 1))
r["e8_vy"] = f"≈ {es(sy8 ** 2 * 1e3, 1)}·10⁻³ m²"
r["e8_vth"] = f"≈ {es(sth8 ** 2 * 1e3, 1)}·10⁻³ rad²"
print(json.dumps(r, ensure_ascii=False, indent=1))
