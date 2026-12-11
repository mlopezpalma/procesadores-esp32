// Arnés de PC para test_voz.py (capítulo de voz): compila dsp_voz.h
// con g++ y aplica un algoritmo a lo que llega por la entrada
// estándar (números separados por blancos). Una salida por línea.
// Uso: arnes_voz modo [argumentos]
//   reductor modo                 x            → y (bloques de 256)
//   nlms L mu norm geigel reten   pares ref d  → e
//   haz d theta fs                pares x1 x2  → y
//   vad n                         x            → 0/1 por bloque
//   mfcc fs                       x            → 13 valores por trama
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "dsp_libro.h"

using std::vector;

static vector<float> lee() {
  vector<float> v;
  double x;
  while (std::scanf("%lf", &x) == 1) v.push_back((float)x);
  return v;
}

static void sale(double y) { std::printf("%.9g\n", y); }

int main(int argc, char** argv) {
  if (argc < 2) return 2;
  const char* modo = argv[1];
  auto A = [&](int i) { return (float)std::atof(argv[i]); };
  vector<float> x = lee();
  const int N = (int)x.size();
  if (!std::strcmp(modo, "reductor")) {
    static dsp::ReductorRuido r;     // 13 kB: fuera de la pila
    r.inicia();
    r.modo = std::atoi(argv[2]);
    float y[dsp::ReductorRuido::H];
    for (int i = 0; i + dsp::ReductorRuido::H <= N;
         i += dsp::ReductorRuido::H) {
      r.bloque(&x[i], y);
      for (float v : y) sale(v);
    }
  } else if (!std::strcmp(modo, "nlms")) {
    const int L = std::atoi(argv[2]);
    vector<float> w(L), mem(2 * L);
    dsp::FiltroNLMS f;
    f.inicia(w.data(), mem.data(), L);
    f.mu = A(3);
    f.normalizado = std::atoi(argv[4]) != 0;
    f.geigel = A(5);
    f.retencion = std::atoi(argv[6]);
    for (int i = 0; i + 1 < N; i += 2) sale(f.paso(x[i], x[i + 1]));
  } else if (!std::strcmp(modo, "haz")) {
    dsp::RetardoSuma b;
    b.inicia(A(2), A(3), A(4));
    for (int i = 0; i + 1 < N; i += 2) sale(b.paso(x[i], x[i + 1]));
  } else if (!std::strcmp(modo, "vad")) {
    const int n = std::atoi(argv[2]);
    dsp::VadSuelo v;
    for (int i = 0; i + n <= N; i += n) sale(v.bloque(&x[i], n));
  } else if (!std::strcmp(modo, "mfcc")) {
    static dsp::Mfcc<> m;
    m.inicia(A(2));
    dsp::Preenfasis pe;
    vector<float> y(N);
    for (int i = 0; i < N; i++) y[i] = pe.paso(x[i]);
    float c[13];
    for (int i = 0; i + 400 <= N; i += 160) {
      m.calcula(&y[i], c);
      for (float v : c) sale(v);
    }
  } else {
    return 3;
  }
  return 0;
}
