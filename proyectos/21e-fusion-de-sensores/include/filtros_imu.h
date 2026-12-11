// Filtros de fusión de una IMU de 6 ejes: complementario, Kalman y
// Madgwick. Entradas: acelerómetro en g y giróscopo en °/s. Salida:
// alabeo y cabeceo en grados. Es C++ puro (sin Arduino.h) para que
// la prueba de python/tests lo compile en el PC y lo compare con
// python/imu/filtros.py. Con -DFILTROS_IMU_DOBLE calcula en double.
#pragma once
#include <cmath>

#ifdef FILTROS_IMU_DOBLE
using real_t = double;
#else
using real_t = float;  // el ESP32 tiene FPU de simple precisión
#endif

namespace imu {

constexpr real_t RAD = real_t(3.14159265358979323846 / 180.0);

struct Angulos {
  real_t alabeo, cabeceo;  // grados
};

// Alabeo y cabeceo que da la gravedad medida (g).
inline Angulos angulosAcel(real_t ax, real_t ay, real_t az) {
  return {std::atan2(ay, az) / RAD,
          std::atan2(-ax, std::sqrt(ay * ay + az * az)) / RAD};
}

// Derivadas de los ángulos de Euler (°/s) a partir del giróscopo.
inline Angulos tasasEuler(real_t gx, real_t gy, real_t gz,
                          Angulos a) {
  real_t f = a.alabeo * RAD, t = a.cabeceo * RAD;
  return {gx + (gy * std::sin(f) + gz * std::cos(f)) * std::tan(t),
          gy * std::cos(f) - gz * std::sin(f)};
}

class Complementario {
 public:
  Complementario(real_t dt, real_t tau) : dt_(dt) {
    alfa_ = tau / (tau + dt);
  }
  void inicia(Angulos a) { ang_ = a; listo_ = true; }
  Angulos paso(const real_t a[3], const real_t g[3]) {
    Angulos m = angulosAcel(a[0], a[1], a[2]);
    if (!listo_) { inicia(m); return ang_; }
    Angulos d = tasasEuler(g[0], g[1], g[2], ang_);
    ang_.alabeo = alfa_ * (ang_.alabeo + d.alabeo * dt_) +
                  (1 - alfa_) * m.alabeo;
    ang_.cabeceo = alfa_ * (ang_.cabeceo + d.cabeceo * dt_) +
                   (1 - alfa_) * m.cabeceo;
    return ang_;
  }

 private:
  real_t dt_, alfa_;
  Angulos ang_{0, 0};
  bool listo_ = false;
};

// Kalman de un eje: estado (ángulo, sesgo del giróscopo).
class Kalman1D {
 public:
  real_t qAng = real_t(0.001), qSes = real_t(0.003);
  real_t r = real_t(0.03);
  real_t ang = 0, sesgo = 0;
  real_t P[2][2] = {{0, 0}, {0, 0}};

  real_t paso(real_t medida, real_t tasa, real_t dt) {
    ang += dt * (tasa - sesgo);  // predicción
    P[0][0] += dt * (dt * P[1][1] - P[0][1] - P[1][0] + qAng);
    P[0][1] -= dt * P[1][1];
    P[1][0] -= dt * P[1][1];
    P[1][1] += qSes * dt;
    real_t s = P[0][0] + r;      // corrección
    real_t k0 = P[0][0] / s, k1 = P[1][0] / s;
    real_t y = medida - ang;
    ang += k0 * y;
    sesgo += k1 * y;
    real_t p00 = P[0][0], p01 = P[0][1];
    P[0][0] -= k0 * p00;
    P[0][1] -= k0 * p01;
    P[1][0] -= k1 * p00;
    P[1][1] -= k1 * p01;
    return ang;
  }
};

class Kalman {
 public:
  explicit Kalman(real_t dt) : dt_(dt) {}
  void inicia(Angulos a) {
    x_.ang = a.alabeo; y_.ang = a.cabeceo; listo_ = true;
  }
  Angulos paso(const real_t a[3], const real_t g[3]) {
    Angulos m = angulosAcel(a[0], a[1], a[2]);
    if (!listo_) { inicia(m); return m; }
    Angulos d = tasasEuler(g[0], g[1], g[2], {x_.ang, y_.ang});
    return {x_.paso(m.alabeo, d.alabeo, dt_),
            y_.paso(m.cabeceo, d.cabeceo, dt_)};
  }

 private:
  real_t dt_;
  Kalman1D x_, y_;
  bool listo_ = false;
};

class Madgwick {
 public:
  Madgwick(real_t dt, real_t beta) : dt_(dt), beta_(beta) {}
  // Cuaternión de partida con guiñada 0 (Euler Z-Y-X).
  void inicia(Angulos a) {
    real_t f = a.alabeo * RAD / 2, t = a.cabeceo * RAD / 2;
    q_[0] = std::cos(f) * std::cos(t);
    q_[1] = std::sin(f) * std::cos(t);
    q_[2] = std::cos(f) * std::sin(t);
    q_[3] = -std::sin(f) * std::sin(t);
  }
  Angulos paso(const real_t a[3], const real_t g[3]) {
    real_t q0 = q_[0], q1 = q_[1], q2 = q_[2], q3 = q_[3];
    real_t gx = g[0] * RAD, gy = g[1] * RAD, gz = g[2] * RAD;
    // derivada del cuaternión por la rotación medida
    real_t d0 = real_t(0.5) * (-q1 * gx - q2 * gy - q3 * gz);
    real_t d1 = real_t(0.5) * (q0 * gx + q2 * gz - q3 * gy);
    real_t d2 = real_t(0.5) * (q0 * gy - q1 * gz + q3 * gx);
    real_t d3 = real_t(0.5) * (q0 * gz + q1 * gy - q2 * gx);
    real_t n = std::sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]);
    if (n > 0) {
      real_t ax = a[0] / n, ay = a[1] / n, az = a[2] / n;
      // error entre la gravedad prevista por q y la medida
      real_t f0 = 2 * (q1 * q3 - q0 * q2) - ax;
      real_t f1 = 2 * (q0 * q1 + q2 * q3) - ay;
      real_t f2 = 2 * (real_t(0.5) - q1 * q1 - q2 * q2) - az;
      // gradiente = Jᵀ·f
      real_t s0 = -2 * q2 * f0 + 2 * q1 * f1;
      real_t s1 = 2 * q3 * f0 + 2 * q0 * f1 - 4 * q1 * f2;
      real_t s2 = -2 * q0 * f0 + 2 * q3 * f1 - 4 * q2 * f2;
      real_t s3 = 2 * q1 * f0 + 2 * q2 * f1;
      real_t ns = std::sqrt(s0 * s0 + s1 * s1 + s2 * s2 + s3 * s3);
      if (ns > 0) {
        d0 -= beta_ * s0 / ns; d1 -= beta_ * s1 / ns;
        d2 -= beta_ * s2 / ns; d3 -= beta_ * s3 / ns;
      }
    }
    q0 += d0 * dt_; q1 += d1 * dt_; q2 += d2 * dt_; q3 += d3 * dt_;
    n = std::sqrt(q0 * q0 + q1 * q1 + q2 * q2 + q3 * q3);
    q_[0] = q0 / n; q_[1] = q1 / n; q_[2] = q2 / n; q_[3] = q3 / n;
    return euler();
  }
  Angulos euler() const {
    real_t q0 = q_[0], q1 = q_[1], q2 = q_[2], q3 = q_[3];
    real_t s = 2 * (q0 * q2 - q3 * q1);
    s = s > 1 ? 1 : (s < -1 ? -1 : s);
    return {std::atan2(2 * (q0 * q1 + q2 * q3),
                       1 - 2 * (q1 * q1 + q2 * q2)) / RAD,
            std::asin(s) / RAD};
  }

 private:
  real_t dt_, beta_;
  real_t q_[4] = {1, 0, 0, 0};
};

}  // namespace imu
