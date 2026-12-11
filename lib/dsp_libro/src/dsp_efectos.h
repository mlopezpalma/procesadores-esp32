// dsp_efectos.h — efectos y dinámica de audio del libro (capítulo 65):
// recorte suave, eco con búfer circular, reverberación de Schroeder,
// trémolo, compresor, puerta de ruido y control automático de
// ganancia. Muestras en float, con fondo de escala ±1.
#pragma once
#include <math.h>
#include <stdint.h>
#include <string.h>

namespace dsp {

// Recorte suave cúbico: y = 1,5x − 0,5x³ en |x| ≤ 1 y ±1 fuera.
// En x = ±1 el valor (±1) y la pendiente (0) empalman sin salto, así
// que los armónicos altos son mucho más débiles que con un recorte duro.
inline float recorte_suave(float x) {
  if (x >= 1.0f) return 1.0f;
  if (x <= -1.0f) return -1.0f;
  return 1.5f * x - 0.5f * x * x * x;
}

// Línea de retardo circular de n muestras (la memoria la pone quien
// llama: en PSRAM si es larga)
class Retardo {
 public:
  void inicia(float* memoria, int n) {
    m_ = memoria; n_ = n; pos_ = 0;
    memset(m_, 0, sizeof(float) * n);
  }
  float lee() const { return m_[pos_]; }   // x[n − N]
  void escribe(float x) { m_[pos_] = x; if (++pos_ == n_) pos_ = 0; }

 private:
  float* m_ = nullptr;
  int n_ = 1, pos_ = 0;
};

// Eco: y = x + mezcla·d, y a la línea entra x + realim·d, con d la
// salida de la línea (D muestras antes). Con |realim| < 1 los ecos se
// apagan: cada vuelta se multiplican por realim.
struct Eco {
  Retardo linea;
  float realim = 0.4f, mezcla = 0.5f;
  float paso(float x) {
    const float d = linea.lee();
    linea.escribe(x + realim * d);
    return x + mezcla * d;
  }
};

// Filtro peine realimentado: y[n] = x[n − D] + g·y[n − D]
struct Peine {
  Retardo linea;
  float g = 0.8f;
  float paso(float x) {
    const float y = linea.lee();
    linea.escribe(x + g * y);
    return y;
  }
};

// Pasa todo de Schroeder: H(z) = (−g + z^−D)/(1 − g·z^−D); |H| = 1.
struct PasaTodo {
  Retardo linea;
  float g = 0.7f;
  float paso(float x) {
    const float d = linea.lee();       // v[n − D]
    const float v = x + g * d;
    linea.escribe(v);
    return d - g * v;
  }
};

// Reverberación de Schroeder (1962): 4 peines en paralelo y 2 pasa
// todo en serie. Cada peine se ajusta a un tiempo de reverberación
// T60: tras T60 segundos su eco ha bajado 60 dB, g^(T60·fs/D) = 10^−3.
struct Schroeder {
  Peine peine[4];
  PasaTodo pt[2];
  float mezcla = 0.3f;
  // memoria: d[0]+…+d[5] floats; d = retardos en muestras
  void inicia(float* memoria, const int d[6], float t60, float fs) {
    for (int k = 0; k < 4; k++) {
      peine[k].linea.inicia(memoria, d[k]);
      memoria += d[k];
      peine[k].g = powf(10.0f, -3.0f * d[k] / (t60 * fs));
    }
    for (int k = 0; k < 2; k++) {
      pt[k].linea.inicia(memoria, d[4 + k]);
      memoria += d[4 + k];
    }
  }
  float paso(float x) {
    float s = 0;
    for (int k = 0; k < 4; k++) s += peine[k].paso(x);
    s = pt[1].paso(pt[0].paso(0.25f * s));
    return (1 - mezcla) * x + mezcla * s;
  }
};

// Trémolo: modula la amplitud con un seno de baja frecuencia,
// g = 1 − p·(1 − cos 2πft)/2, de 1 a 1 − p.
struct Tremolo {
  float profundidad = 0.5f, fase = 0, incremento = 0;
  void frecuencia(float f, float fs) {
    incremento = 2.0f * (float)M_PI * f / fs;
  }
  float paso(float x) {
    const float g = 1.0f - profundidad * 0.5f * (1.0f - cosf(fase));
    fase += incremento;
    if (fase > 2.0f * (float)M_PI) fase -= 2.0f * (float)M_PI;
    return g * x;
  }
};

// Coeficiente de un suavizado exponencial con constante de tiempo tau:
// tras tau segundos un escalón ha recorrido el 63 % (1 − 1/e).
inline float coef_tiempo(float tau_s, float fs) {
  return expf(-1.0f / (tau_s * fs));
}

// Curva estática del compresor en dB (umbral T, razón R, codo W):
// por debajo de T − W/2 no cambia; por encima de T + W/2 sale
// T + (x − T)/R; en el codo, una parábola que empalma valor y pendiente.
inline float curva_compresor(float x_db, float T, float R, float W) {
  const float d = x_db - T;
  if (2 * d < -W) return x_db;
  if (2 * d > W) return T + d / R;
  const float u = d + W / 2;
  return x_db + (1.0f / R - 1.0f) * u * u / (2 * W);
}

// Compresor con detector de pico: el nivel sube con la constante de
// ataque y baja con la de relajación; la ganancia es curva − nivel.
// Con razón muy grande es un limitador. Con ganancia_db > 0 compensa
// lo que el compresor quita (ganancia de recuperación).
struct Compresor {
  float T = -20, R = 4, W = 6, ganancia_db = 0;
  float a_ataque = 0, a_relaj = 0, nivel_db = -120;
  void tiempos(float ataque_s, float relajacion_s, float fs) {
    a_ataque = coef_tiempo(ataque_s, fs);
    a_relaj = coef_tiempo(relajacion_s, fs);
  }
  float ganancia_actual_db() const {
    return curva_compresor(nivel_db, T, R, W) - nivel_db + ganancia_db;
  }
  float paso(float x) {
    const float xdb = 20.0f * log10f(fabsf(x) + 1e-9f);
    const float a = xdb > nivel_db ? a_ataque : a_relaj;
    nivel_db = a * nivel_db + (1 - a) * xdb;
    return x * powf(10.0f, ganancia_actual_db() / 20.0f);
  }
};

// Puerta de ruido: deja pasar si el nivel supera el umbral; si no,
// atenúa «rango» dB. Usa el mismo detector que el compresor y una
// histéresis de 3 dB para no abrir y cerrar con cada pico.
struct Puerta {
  float umbral = -50, rango = 40, nivel_db = -120;
  float a_ataque = 0, a_relaj = 0, g = 0;   // g en dB
  bool abierta = false;
  void tiempos(float ataque_s, float relajacion_s, float fs) {
    a_ataque = coef_tiempo(ataque_s, fs);
    a_relaj = coef_tiempo(relajacion_s, fs);
  }
  float paso(float x) {
    const float xdb = 20.0f * log10f(fabsf(x) + 1e-9f);
    const float a = xdb > nivel_db ? a_ataque : a_relaj;
    nivel_db = a * nivel_db + (1 - a) * xdb;
    if (nivel_db > umbral) abierta = true;
    else if (nivel_db < umbral - 3) abierta = false;
    const float objetivo = abierta ? 0.0f : -rango;
    const float a2 = objetivo > g ? a_ataque : a_relaj;
    g = a2 * (g - objetivo) + objetivo;
    return x * powf(10.0f, g / 20.0f);
  }
};

// Control automático de ganancia por bloques: mide el nivel eficaz y
// mueve la ganancia hacia la que deja el bloque en «objetivo» dBFS,
// con una velocidad máxima en dB por bloque y una ganancia máxima.
struct CAG {
  float objetivo = -18, ganancia_max = 30, paso_max = 0.05f;
  float ganancia = 0;   // dB
  float puerta = -60;   // por debajo no se sube (sería ruido)
  void bloque(float* x, int n) {
    double s = 0;
    for (int i = 0; i < n; i++) s += (double)x[i] * x[i];
    const float niv = 10.0f * (float)log10(s / n + 1e-20) + 3.01f;
    if (niv > puerta) {
      float d = objetivo - (niv + ganancia);
      if (d > paso_max) d = paso_max;
      if (d < -4 * paso_max) d = -4 * paso_max;   // baja más deprisa
      ganancia += d;
      if (ganancia > ganancia_max) ganancia = ganancia_max;
    }
    const float g = powf(10.0f, ganancia / 20.0f);
    for (int i = 0; i < n; i++) x[i] *= g;
  }
};

// Mezcla de dos señales sin saturar: suma ponderada y recorte suave
inline float mezcla(float a, float b, float ga, float gb) {
  return recorte_suave(ga * a + gb * b);
}

}  // namespace dsp
