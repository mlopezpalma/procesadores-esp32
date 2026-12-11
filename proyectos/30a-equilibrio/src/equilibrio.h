// Control del robot de equilibrio: filtro complementario de un eje y
// cascada ángulo ← velocidad, o LQR. Las mismas ecuaciones que las
// clases ImuSimulada, Cascada y Lqr de repo/python/robot/pendulo.py.
// θ es la inclinación (rad, + hacia delante) y v la velocidad del eje
// de las ruedas respecto al suelo (m/s). La salida u son voltios.
#pragma once
#include <math.h>

struct Complementario1 {
  float tau = 0.5f;   // s: por debajo de 1/(2πτ) manda el acelerómetro
  float angulo = NAN;
  // aDel, aArr: aceleración en los ejes «adelante» y «arriba» (m/s²)
  // giro: velocidad angular de cabeceo (rad/s); dt en s
  float paso(float aDel, float aArr, float giro, float dt) {
    const float acel = atan2f(-aDel, aArr);
    if (isnan(angulo)) angulo = acel;
    const float alfa = tau / (tau + dt);
    angulo = alfa * (angulo + giro * dt) + (1 - alfa) * acel;
    return angulo;
  }
};

struct Ganancias {
  float kpA = 80, kdA = 10;      // V/rad y V·s/rad (lazo de ángulo)
  float kpV = 0.8f, kiV = 0.8f;  // rad·s/m y rad/m (lazo de velocidad)
  bool lqr = false;
  float K[4] = {-4.169f, -51.74f, -38.08f, -5.572f};  // de cap30.py
};

class Equilibrio {
 public:
  static constexpr float TH_REF_MAX = 0.1396f;  // 8° de inclinación
  float vBat = 12.0f;

  void reiniciar() { integral_ = thRef_ = x_ = 0; n_ = 0; }
  float thRef() const { return thRef_; }

  // Un periodo dt del lazo. El de velocidad corre 1 de cada «divisor».
  float paso(const Ganancias& g, float th, float dth, float v,
             float vRef, float dt, int divisor) {
    float u;
    if (g.lqr) {               // u = −K·[x, θ, v, θ̇]
      x_ += (v - vRef) * dt;
      u = -(g.K[0] * x_ + g.K[1] * th + g.K[2] * (v - vRef) +
            g.K[3] * dth);
    } else {
      if (n_ % divisor == 0) {  // exterior: velocidad → θ_ref (PI)
        const float e = vRef - v;
        const float cand = integral_ + g.kiV * e * dt * divisor;
        const float ref = g.kpV * e + cand;
        if (fabsf(ref) < TH_REF_MAX) integral_ = cand;  // anti-windup
        thRef_ = fminf(TH_REF_MAX, fmaxf(-TH_REF_MAX, ref));
      }
      n_++;
      u = g.kpA * (th - thRef_) + g.kdA * dth;  // interior: PD
    }
    return fminf(vBat, fmaxf(-vBat, u));
  }

 private:
  float integral_ = 0, thRef_ = 0, x_ = 0;
  unsigned n_ = 0;
};
