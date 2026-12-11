// Arnés de PC para test_dsp.py (capítulos 64 y 65): compila la cabecera
// común dsp_libro.h con g++ y aplica un algoritmo a las muestras que
// llegan por la entrada estándar (un número por línea). Escribe una
// salida por línea con 9 cifras significativas.
// Uso: arnes modo [argumentos]
//   fir_f32 coef.txt        fir_q15 coefq.txt (enteros)
//   sos_f32 sos.txt (5 por fila)   sos_q14 sosq.txt (enteros)
//   goertzel n fs f         dtmf n fs        tono n fs fmin fmax
//   vad n                   compresor T R W ataque relaj fs
//   puerta umbral rango ataque relaj fs      cag n
//   eco D realim mezcla     schroeder fs t60 d0 d1 d2 d3 d4 d5
//   tremolo f fs prof       recorte          cookbook tipo f0 fs q g
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include "dsp_libro.h"

using std::vector;

static vector<double> lee_entrada() {
  vector<double> v;
  double x;
  while (std::scanf("%lf", &x) == 1) v.push_back(x);
  return v;
}

static vector<double> lee_archivo(const char* ruta) {
  vector<double> v;
  FILE* f = std::fopen(ruta, "r");
  double x;
  while (f && std::fscanf(f, "%lf", &x) == 1) v.push_back(x);
  if (f) std::fclose(f);
  return v;
}

static void sale(double y) { std::printf("%.9g\n", y); }

int main(int argc, char** argv) {
  if (argc < 2) return 2;
  const char* modo = argv[1];
  auto A = [&](int i) { return std::atof(argv[i]); };
  if (!std::strcmp(modo, "cookbook")) {          // sin entrada
    float c[5];
    dsp::cookbook(std::atoi(argv[2]), A(3), A(4), A(5), A(6), c);
    for (float v : c) sale(v);
    return 0;
  }
  vector<double> x = lee_entrada();
  const int N = (int)x.size();
  vector<float> xf(x.begin(), x.end());
  if (!std::strcmp(modo, "fir_f32")) {
    vector<double> hd = lee_archivo(argv[2]);
    vector<float> h(hd.begin(), hd.end()), mem(2 * h.size());
    dsp::FirF32 f;
    f.inicia(h.data(), (int)h.size(), mem.data());
    for (float v : xf) sale(f.paso(v));
  } else if (!std::strcmp(modo, "fir_q15")) {
    vector<double> hd = lee_archivo(argv[2]);
    vector<int16_t> h(hd.begin(), hd.end()), mem(2 * h.size());
    dsp::FirQ15 f;
    f.inicia(h.data(), (int)h.size(), mem.data());
    for (double v : x) sale(f.paso((int16_t)v));
  } else if (!std::strcmp(modo, "sos_f32")) {
    vector<double> c = lee_archivo(argv[2]);
    const int s = (int)c.size() / 5;
    vector<float> cf(c.begin(), c.end());
    dsp::SosF32<16> f;
    f.inicia(reinterpret_cast<const float(*)[5]>(cf.data()), s);
    for (float v : xf) sale(f.paso(v));
  } else if (!std::strcmp(modo, "sos_q14")) {
    vector<double> c = lee_archivo(argv[2]);
    const int s = (int)c.size() / 5;
    vector<int16_t> ci(c.begin(), c.end());
    dsp::SosQ14<16> f;
    f.inicia(reinterpret_cast<const int16_t(*)[5]>(ci.data()), s);
    for (double v : x) sale(f.paso((int16_t)v));
  } else if (!std::strcmp(modo, "goertzel")) {
    const int n = std::atoi(argv[2]);
    for (int i = 0; i + n <= N; i += n)
      sale(dsp::goertzel(&xf[i], n, A(4), A(3)));
  } else if (!std::strcmp(modo, "dtmf")) {
    const int n = std::atoi(argv[2]);
    for (int i = 0; i + n <= N; i += n) {
      const char t = dsp::dtmf(&xf[i], n, A(3));
      std::printf("%c\n", t ? t : '-');
    }
  } else if (!std::strcmp(modo, "tono")) {
    const int n = std::atoi(argv[2]);
    for (int i = 0; i + n <= N; i += n)
      sale(dsp::tono_autocorrelacion(&xf[i], n, A(3), A(4), A(5)));
  } else if (!std::strcmp(modo, "vad")) {
    const int n = std::atoi(argv[2]);
    dsp::DetectorVoz v;
    for (int i = 0; i + n <= N; i += n) sale(v.bloque(&xf[i], n));
  } else if (!std::strcmp(modo, "compresor")) {
    dsp::Compresor c;
    c.T = A(2); c.R = A(3); c.W = A(4);
    c.tiempos(A(5), A(6), A(7));
    for (float v : xf) sale(c.paso(v));
  } else if (!std::strcmp(modo, "puerta")) {
    dsp::Puerta p;
    p.umbral = A(2); p.rango = A(3);
    p.tiempos(A(4), A(5), A(6));
    for (float v : xf) sale(p.paso(v));
  } else if (!std::strcmp(modo, "cag")) {
    const int n = std::atoi(argv[2]);
    dsp::CAG c;
    for (int i = 0; i + n <= N; i += n) {
      c.bloque(&xf[i], n);
      for (int k = 0; k < n; k++) sale(xf[i + k]);
    }
  } else if (!std::strcmp(modo, "eco")) {
    vector<float> mem(std::atoi(argv[2]));
    dsp::Eco e;
    e.linea.inicia(mem.data(), (int)mem.size());
    e.realim = A(3); e.mezcla = A(4);
    for (float v : xf) sale(e.paso(v));
  } else if (!std::strcmp(modo, "schroeder")) {
    int d[6], total = 0;
    for (int k = 0; k < 6; k++) total += d[k] = std::atoi(argv[4 + k]);
    vector<float> mem(total);
    dsp::Schroeder s;
    s.inicia(mem.data(), d, A(3), A(2));
    s.mezcla = 1.0f;
    for (float v : xf) sale(s.paso(v));
  } else if (!std::strcmp(modo, "tremolo")) {
    dsp::Tremolo t;
    t.frecuencia(A(2), A(3));
    t.profundidad = A(4);
    for (float v : xf) sale(t.paso(v));
  } else if (!std::strcmp(modo, "recorte")) {
    for (float v : xf) sale(dsp::recorte_suave(v));
  } else {
    return 3;
  }
  return 0;
}
