"""Robot de equilibrio: péndulo invertido sobre dos ruedas (capítulo 30).

Modelo plano (las dos ruedas giran igual). Coordenadas generalizadas:
x, posición del eje de las ruedas, y θ, inclinación del cuerpo respecto
a la vertical (positiva hacia delante, en el sentido de x creciente).
El motor gira la rueda RESPECTO al cuerpo: ψ = x/r − θ es el ángulo que
ven el encoder y la reductora.

Energía cinética y potencial (Lagrange):
    T = ½·(m_r + I_r/r²)·ẋ² + ½·M·(ẋ² + 2·l·cosθ·ẋ·θ̇ + l²·θ̇²) + ½·I_c·θ̇² + ½·J_red·ψ̇²
    V = M·g·l·cosθ
con J_red = 2·J·N² la inercia de los dos rotores vista desde la rueda.

Ecuaciones:
    a11·ẍ + a12(θ)·θ̈ − M·l·sinθ·θ̇² = τ/r
    a12(θ)·ẍ + a22·θ̈ − M·g·l·sinθ  = −τ
    a11 = m_r + I_r/r² + M + J_red/r²,  a12 = M·l·cosθ − J_red/r,  a22 = M·l² + I_c + J_red
Par de los dos motores en la rueda (inductancia despreciada: τe ≪ τ del péndulo):
    τ = 2·N·k·(u − k·N·ψ̇)/R − 2·b·N²·ψ̇

Los parámetros de ROBOT_EQUILIBRIO son una HIPÓTESIS del libro: un robot
de unos 0,9 kg con dos motorreductores como el del capítulo 25.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from control.motor import MOTOR_EJEMPLO, Motor, expm

G = 9.81


@dataclass(frozen=True)
class Equilibrio:
    M: float = 0.80          # kg: cuerpo (chasis, batería, placas, estátores)
    l: float = 0.07          # m: del eje de las ruedas al centro de masas
    I_c: float = 3.0e-3      # kg·m²: inercia del cuerpo respecto a su centro de masas
    m_r: float = 0.06        # kg: las dos ruedas
    r: float = 0.0325        # m: radio de rueda
    motor: Motor = MOTOR_EJEMPLO
    V_bat: float = 12.0      # V
    h_imu: float = 0.10      # m: altura de la IMU sobre el eje

    @property
    def I_r(self) -> float:
        return 0.5 * self.m_r * self.r ** 2          # discos macizos

    @property
    def J_red(self) -> float:
        return 2 * self.motor.J * self.motor.N ** 2


ROBOT_EQUILIBRIO = Equilibrio()


def par_motores(p: Equilibrio, u: float, dpsi: float) -> float:
    m = p.motor
    return 2 * m.N * m.k * (u - m.k * m.N * dpsi) / m.R - 2 * m.b * m.N ** 2 * dpsi


def aceleraciones(p: Equilibrio, s, u: float, perturbacion: float = 0.0) -> tuple[float, float]:
    """ẍ y θ̈ del modelo no lineal. s = (x, θ, ẋ, θ̇). `perturbacion` es una
    fuerza horizontal (N) aplicada en el centro de masas (un empujón)."""
    _, th, dx, dth = s
    a11 = p.m_r + p.I_r / p.r ** 2 + p.M + p.J_red / p.r ** 2
    a12 = p.M * p.l * math.cos(th) - p.J_red / p.r
    a22 = p.M * p.l ** 2 + p.I_c + p.J_red
    tau = par_motores(p, u, dx / p.r - dth)
    f1 = tau / p.r + p.M * p.l * math.sin(th) * dth ** 2 + perturbacion
    f2 = -tau + p.M * G * p.l * math.sin(th) + perturbacion * p.l * math.cos(th)
    det = a11 * a22 - a12 * a12
    return (a22 * f1 - a12 * f2) / det, (a11 * f2 - a12 * f1) / det


def derivada(p: Equilibrio, s, u: float, perturbacion: float = 0.0) -> np.ndarray:
    ddx, ddth = aceleraciones(p, s, u, perturbacion)
    return np.array([s[2], s[3], ddx, ddth])


def rk4(p: Equilibrio, s, u: float, h: float, perturbacion: float = 0.0) -> np.ndarray:
    k1 = derivada(p, s, u, perturbacion)
    k2 = derivada(p, s + h / 2 * k1, u, perturbacion)
    k3 = derivada(p, s + h / 2 * k2, u, perturbacion)
    k4 = derivada(p, s + h * k3, u, perturbacion)
    return s + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def linealizar(p: Equilibrio = ROBOT_EQUILIBRIO, eps: float = 1e-6) -> tuple[np.ndarray, np.ndarray]:
    """A y B de ṡ = A·s + B·u alrededor de s = 0, por diferencias centradas."""
    A = np.zeros((4, 4))
    B = np.zeros((4, 1))
    for j in range(4):
        d = np.zeros(4)
        d[j] = eps
        A[:, j] = (derivada(p, d, 0.0) - derivada(p, -d, 0.0)) / (2 * eps)
    B[:, 0] = (derivada(p, np.zeros(4), eps) - derivada(p, np.zeros(4), -eps)) / (2 * eps)
    return A, B


def polo_pendulo_simple(p: Equilibrio = ROBOT_EQUILIBRIO) -> float:
    """√(M·g·l/(M·l² + I_c)): el polo inestable si las ruedas no se movieran."""
    return math.sqrt(p.M * G * p.l / (p.M * p.l ** 2 + p.I_c))


def discretizar(A: np.ndarray, B: np.ndarray, dt: float) -> tuple[np.ndarray, np.ndarray]:
    n, m = B.shape
    Mx = np.zeros((n + m, n + m))
    Mx[:n, :n], Mx[:n, n:] = A, B
    E = expm(Mx * dt)
    return E[:n, :n], E[:n, n:]


def lqr_discreto(Ad: np.ndarray, Bd: np.ndarray, Q: np.ndarray, Rm: np.ndarray,
                 iteraciones: int = 20000, tol: float = 1e-12) -> np.ndarray:
    """K de u = −K·s que minimiza Σ sᵀQs + uᵀRu. Ecuación de Riccati iterada."""
    P = Q.copy()
    for _ in range(iteraciones):
        K = np.linalg.solve(Rm + Bd.T @ P @ Bd, Bd.T @ P @ Ad)
        Pn = Q + Ad.T @ P @ (Ad - Bd @ K)
        if np.max(np.abs(Pn - P)) < tol * max(1.0, np.max(np.abs(P))):
            P = Pn
            break
        P = Pn
    return np.linalg.solve(Rm + Bd.T @ P @ Bd, Bd.T @ P @ Ad)


# ---------------------------------------------------------------------------
# Controladores. Todos ven lo mismo que el programa de la placa: el ángulo
# estimado, la velocidad del giróscopo y la velocidad de las ruedas medida
# con los encoders (v = r·(ψ̇ + θ̇): el encoder mide la rueda respecto al cuerpo).
# ---------------------------------------------------------------------------

@dataclass
class Cascada:
    """Lazo interior PD de ángulo a 500 Hz y lazo exterior PI de velocidad a 100 Hz.

    Interior:  u = kp_a·(θ − θ_ref) + kd_a·θ̇           (V)
    Exterior:  θ_ref = kp_v·(v_ref − v) + ki_v·∫(v_ref − v)dt, limitado a ±θ_ref_max
    Para acelerar hacia delante el cuerpo tiene que inclinarse hacia delante,
    por eso un defecto de velocidad pide una inclinación positiva... después
    de que las ruedas retrocedan un poco para conseguirla (fase no mínima).
    """
    kp_a: float = 80.0
    kd_a: float = 6.0
    kp_v: float = 0.10
    ki_v: float = 0.10
    dt: float = 0.002
    divisor: int = 5
    th_ref_max: float = math.radians(8)
    v_bat: float = 12.0
    integral: float = field(default=0.0, init=False)
    th_ref: float = field(default=0.0, init=False)
    n: int = field(default=0, init=False)

    def actualizar(self, th: float, dth: float, v: float, v_ref: float = 0.0) -> float:
        if self.n % self.divisor == 0:
            e = v_ref - v
            cand = self.integral + self.ki_v * e * self.dt * self.divisor
            ref = self.kp_v * e + cand
            if abs(ref) < self.th_ref_max:
                self.integral = cand
            self.th_ref = max(-self.th_ref_max, min(self.th_ref_max, ref))
        self.n += 1
        u = self.kp_a * (th - self.th_ref) + self.kd_a * dth
        return max(-self.v_bat, min(self.v_bat, u))


@dataclass
class Lqr:
    """u = −K·[x, θ, ẋ, θ̇] con la posición x integrada de la velocidad de las ruedas."""
    K: np.ndarray
    dt: float = 0.002
    v_bat: float = 12.0
    x: float = field(default=0.0, init=False)

    def actualizar(self, th: float, dth: float, v: float, v_ref: float = 0.0) -> float:
        self.x += (v - v_ref) * self.dt
        s = np.array([self.x, th, v - v_ref, dth])
        return float(max(-self.v_bat, min(self.v_bat, -(self.K @ s).item())))


def ganancia_lqr(p: Equilibrio = ROBOT_EQUILIBRIO, dt: float = 0.002,
                 q=(1.0, 50.0, 1.0, 0.5), r_u: float = 0.05) -> np.ndarray:
    A, B = linealizar(p)
    Ad, Bd = discretizar(A, B, dt)
    return lqr_discreto(Ad, Bd, np.diag(q), np.array([[r_u]]))


@dataclass
class ImuSimulada:
    """Acelerómetro y giróscopo a la altura h_imu, con filtro complementario.

    El acelerómetro mide la fuerza específica (aceleración − gravedad) en ejes
    del cuerpo, así que al acelerar el robot su ángulo se equivoca en ≈ a/g.
    El giróscopo mide θ̇ más un sesgo y ruido.
    """
    p: Equilibrio = ROBOT_EQUILIBRIO
    dt: float = 0.002
    tau: float = 0.5
    sesgo: float = 0.0              # rad/s
    ruido_giro: float = 0.0         # rad/s (desviación por muestra)
    ruido_acel: float = 0.0         # m/s² (desviación por muestra)
    semilla: int = 3
    angulo: float | None = field(default=None, init=False)

    def __post_init__(self):
        self.rng = np.random.default_rng(self.semilla)

    def medir(self, s, ddx: float, ddth: float) -> tuple[float, float]:
        _, th, _, dth = s
        h = self.p.h_imu
        ax = ddx + h * math.cos(th) * ddth - h * math.sin(th) * dth ** 2
        az = -h * math.sin(th) * ddth - h * math.cos(th) * dth ** 2 + G
        a_del = ax * math.cos(th) - az * math.sin(th)       # eje «adelante» del cuerpo
        a_arr = ax * math.sin(th) + az * math.cos(th)       # eje «arriba» del cuerpo
        a_del += self.ruido_acel * self.rng.standard_normal()
        a_arr += self.ruido_acel * self.rng.standard_normal()
        giro = dth + self.sesgo + self.ruido_giro * self.rng.standard_normal()
        th_acel = math.atan2(-a_del, a_arr)
        if self.angulo is None:
            self.angulo = th_acel
        alfa = self.tau / (self.tau + self.dt)
        self.angulo = alfa * (self.angulo + giro * self.dt) + (1 - alfa) * th_acel
        return self.angulo, giro


def simular(ctrl, t_final: float, p: Equilibrio = ROBOT_EQUILIBRIO, th0_grados: float = 5.0,
            dt: float = 0.002, sub: int = 4, imu: ImuSimulada | None = None, v_ref=0.0,
            empujon: tuple[float, float, float] | None = None, retardo: int = 0
            ) -> dict[str, np.ndarray]:
    """Lazo muestreado: cada dt se mide, se calcula u y se mantiene durante dt.

    imu=None usa la medida ideal (θ y θ̇ exactos). `empujon` = (t0, duración, fuerza N).
    `retardo` = periodos completos entre la medida y la aplicación de u.
    """
    s = np.array([0.0, math.radians(th0_grados), 0.0, 0.0])
    n = int(round(t_final / dt))
    h = dt / sub
    vref = v_ref if callable(v_ref) else (lambda t, c=float(v_ref): c)
    datos = {c: np.zeros(n) for c in ("t", "x", "th", "v", "u", "th_est")}
    pendientes = [0.0] * retardo
    ddx = ddth = 0.0
    for j in range(n):
        t = j * dt
        if imu is None:
            th_m, dth_m = s[1], s[3]
        else:
            th_m, dth_m = imu.medir(s, ddx, ddth)
        v_med = s[2]                      # = r·(ψ̇ + θ̇): ruedas respecto al suelo
        u = ctrl.actualizar(th_m, dth_m, v_med, vref(t))
        pendientes.append(u)
        u_aplicada = pendientes.pop(0)
        for c, val in zip(datos, (t, s[0], s[1], s[2], u_aplicada, th_m)):
            datos[c][j] = val
        f = 0.0
        if empujon and empujon[0] <= t < empujon[0] + empujon[1]:
            f = empujon[2]
        for _ in range(sub):
            s = rk4(p, s, u_aplicada, h, f)
        ddx, ddth = aceleraciones(p, s, u_aplicada, f)
        if abs(s[1]) > math.radians(60):  # se ha caído
            for c in datos:
                datos[c] = datos[c][:j + 1]
            break
    return datos


def se_cae(d: dict[str, np.ndarray], t_final: float) -> bool:
    return d["t"][-1] < t_final - 0.01 or abs(d["th"][-1]) > math.radians(30)


def polos_cascada(c: Cascada, p: Equilibrio = ROBOT_EQUILIBRIO, dt: float | None = None,
                  retardo: int = 0) -> np.ndarray:
    """Polos del lazo cerrado lineal y discreto con la cascada (los dos lazos a 1/dt).

    Estado: [θ, ẋ, θ̇, I, u retrasadas…] (x no interviene). Sin saturaciones y con medida ideal.
    u = kp_a·(θ − kp_v·(v_ref − ẋ) − I) + kd_a·θ̇,   I[n+1] = I[n] + ki_v·dt·(v_ref − ẋ)
    """
    dt = dt or c.dt
    A, B = linealizar(p)
    Ad, Bd = discretizar(A, B, dt)
    Kc = np.array([0.0, c.kp_a, c.kp_a * c.kp_v, c.kd_a])     # u = Kc·s − kp_a·I
    n = 5 + retardo
    F = np.zeros((n, n))
    F[:4, :4] = Ad
    fila_u = np.zeros(n)
    fila_u[:4] = Kc
    fila_u[4] = -c.kp_a
    if retardo == 0:
        F[:4, :] += Bd @ fila_u[None, :]
    else:
        F[:4, n - 1] = Bd[:, 0]           # se aplica la u más vieja
        F[5, :] = fila_u                  # la nueva u entra en la cola
        for j in range(6, n):
            F[j, j - 1] = 1.0
    F[4, 4] = 1.0
    F[4, 2] = -c.ki_v * dt
    # La posición x no influye en nada (la cascada no la mira): su polo z = 1
    # no dice nada de la estabilidad del equilibrio. Se quita esa fila y columna.
    return np.linalg.eigvals(F[1:, 1:])


def polos_lqr(K: np.ndarray, p: Equilibrio = ROBOT_EQUILIBRIO, dt: float = 0.002) -> np.ndarray:
    A, B = linealizar(p)
    Ad, Bd = discretizar(A, B, dt)
    return np.linalg.eigvals(Ad - Bd @ K)
