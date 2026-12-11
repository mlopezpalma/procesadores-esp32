// red_int8.h — inferencia int8 mínima con la aritmética de TFLite.
// Capítulos 68 y 69. Sin memoria dinámica ni dependencias: compila
// igual en la placa y en el PC (g++), y por eso sirve para comprobar
// byte a byte lo que da TensorFlow Lite en Python. Capas: CONV_2D,
// MAX_POOL_2D, FULLY_CONNECTED y RESHAPE. La red la describe la
// cabecera que genera python/tinyml/exportar.py.
#pragma once
#include <stdint.h>

namespace red_int8 {

enum Tipo : uint8_t { CONV = 0, MAXPOOL = 1, DENSA = 2, FORMA = 3 };

struct Capa {
  uint8_t tipo;
  int16_t eh, ew, ec;          // entrada: alto, ancho, canales
  int16_t sh, sw, sc;          // salida
  int8_t kh, kw, ph, pw;       // núcleo y paso
  int8_t pad_h, pad_w;         // relleno arriba y a la izquierda
  int16_t cero_ent, cero_sal;  // puntos cero de entrada y salida
  int8_t act_min, act_max;     // recorte (ReLU fusionada)
  const int8_t* pesos;    // CONV: [sc][kh][kw][ec]; DENSA: [sc][ec]
  const int32_t* sesgos;  // [sc], escala s_x·s_w
  const int32_t* mult;    // multiplicador en coma fija, por canal
  const int8_t* desp;     // desplazamiento, por canal
  uint8_t por_canal;      // 1: un mult por canal; 0: uno solo
};

struct Red {
  const Capa* capas;
  int n_capas;
  int tam_max;  // mayor tensor de activación (bytes)
  int n_ent, n_sal;
  float esc_ent;
  int cero_ent;  // cuantización de la entrada
  float esc_sal;
  int cero_sal;  // y de la salida
};

// ---- coma fija, idéntica a tensorflow/lite/kernels/internal/common.h
inline int32_t alto_doble(int32_t a, int32_t b) {
  if (a == INT32_MIN && b == INT32_MIN) return INT32_MAX;
  int64_t ab = int64_t(a) * int64_t(b);
  int32_t empuje = ab >= 0 ? (1 << 30) : (1 - (1 << 30));
  return int32_t((ab + empuje) / (int64_t(1) << 31));
}

inline int32_t divide_pot2(int32_t x, int e) {
  const int32_t mascara = int32_t((int64_t(1) << e) - 1);
  const int32_t resto = x & mascara;
  const int32_t umbral = (mascara >> 1) + (x < 0 ? 1 : 0);
  return (x >> e) + (resto > umbral ? 1 : 0);
}

inline int32_t mbqm(int32_t x, int32_t mult, int desp) {
  int izq = desp > 0 ? desp : 0, der = desp > 0 ? 0 : -desp;
  return divide_pot2(alto_doble(int32_t(uint32_t(x) << izq), mult),
                     der);
}

inline int8_t saturar(int32_t v, int lo, int hi) {
  return int8_t(v < lo ? lo : (v > hi ? hi : v));
}

// ---- capas
inline void conv(const Capa& c, const int8_t* x, int8_t* y) {
  for (int oy = 0; oy < c.sh; oy++)
    for (int ox = 0; ox < c.sw; ox++)
      for (int oc = 0; oc < c.sc; oc++) {
        int32_t acc = c.sesgos[oc];
        for (int ky = 0; ky < c.kh; ky++) {
          int iy = oy * c.ph + ky - c.pad_h;
          if (iy < 0 || iy >= c.eh) continue;  // relleno: no suma
          for (int kx = 0; kx < c.kw; kx++) {
            int ix = ox * c.pw + kx - c.pad_w;
            if (ix < 0 || ix >= c.ew) continue;
            const int8_t* px = x + (iy * c.ew + ix) * c.ec;
            const int8_t* w =
                c.pesos + ((oc * c.kh + ky) * c.kw + kx) * c.ec;
            for (int ic = 0; ic < c.ec; ic++)
              acc += (int32_t(px[ic]) - c.cero_ent) * w[ic];
          }
        }
        int k = c.por_canal ? oc : 0;
        int32_t v = mbqm(acc, c.mult[k], c.desp[k]) + c.cero_sal;
        y[(oy * c.sw + ox) * c.sc + oc] =
            saturar(v, c.act_min, c.act_max);
      }
}

inline void maxpool(const Capa& c, const int8_t* x, int8_t* y) {
  for (int oy = 0; oy < c.sh; oy++)
    for (int ox = 0; ox < c.sw; ox++)
      for (int ch = 0; ch < c.sc; ch++) {
        int m = -128;
        for (int ky = 0; ky < c.kh; ky++)
          for (int kx = 0; kx < c.kw; kx++) {
            int v =
                x[((oy * c.ph + ky) * c.ew + ox * c.pw + kx) * c.ec +
                  ch];
            if (v > m) m = v;
          }
        y[(oy * c.sw + ox) * c.sc + ch] =
            saturar(m, c.act_min, c.act_max);
      }
}

inline void densa(const Capa& c, const int8_t* x, int8_t* y) {
  for (int o = 0; o < c.sc; o++) {
    int32_t acc = c.sesgos[o];
    const int8_t* w = c.pesos + o * c.ec;
    for (int i = 0; i < c.ec; i++)
      acc += (int32_t(x[i]) - c.cero_ent) * w[i];
    int k = c.por_canal ? o : 0;
    y[o] = saturar(mbqm(acc, c.mult[k], c.desp[k]) + c.cero_sal,
                   c.act_min, c.act_max);
  }
}

// Una inferencia. 'trabajo' debe tener 2·tam_max bytes: las capas se
// alternan entre sus dos mitades (entrada → mitad A → mitad B → …).
inline void inferir(const Red& r, const int8_t* entrada, int8_t* salida,
                    int8_t* trabajo) {
  const int8_t* x = entrada;
  int8_t* mitad[2] = {trabajo, trabajo + r.tam_max};
  int turno = 0;
  for (int i = 0; i < r.n_capas; i++) {
    const Capa& c = r.capas[i];
    if (c.tipo == FORMA) continue;  // solo cambia la forma
    int8_t* y = mitad[turno];
    if (c.tipo == CONV)
      conv(c, x, y);
    else if (c.tipo == MAXPOOL)
      maxpool(c, x, y);
    else
      densa(c, x, y);
    x = y;
    turno ^= 1;
  }
  for (int i = 0; i < r.n_sal; i++) salida[i] = x[i];
}

// Ayudas para la entrada y la salida en coma flotante.
inline int8_t cuantizar(const Red& r, float v) {
  float q = v / r.esc_ent;
  int32_t e = int32_t(q >= 0 ? q + 0.5f : q - 0.5f) + r.cero_ent;
  return saturar(e, -128, 127);
}
inline float descuantizar(const Red& r, int8_t q) {
  return (int32_t(q) - r.cero_sal) * r.esc_sal;
}

}  // namespace red_int8
