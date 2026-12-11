// Arnés de las pruebas de TinyML (caps. 68 y 69): ejecuta en el PC la
// misma red_int8.h que la placa. Se compila con
//   g++ -I<include del proyecto> -DMODELO_H='"modelo_x.h"' -DRED=red_x
// Modo «red»: lee n y n vectores int8 por la entrada estándar y escribe
// las salidas int8. Modo «bandas» (con -DBANDAS): lee n ventanas de 256
// muestras en coma flotante y escribe sus 32 bandas. Modo «fomo» (con
// -DFOMO): lee n rejillas de 12×12×3 probabilidades y escribe, por
// rejilla, el número de objetos y cada uno como «x y clase».
#include <cstdio>
#include <vector>
#ifdef BANDAS
#include "bandas.h"
#elif defined(FOMO)
#include "fomo.h"
#else
#include MODELO_H
#endif

int main() {
  int n;
  if (scanf("%d", &n) != 1) return 1;
#ifdef FOMO
  static float prob[REJILLA][REJILLA][CLASES];
  for (int k = 0; k < n; k++) {
    for (auto& f : prob) for (auto& c : f) for (auto& v : c) scanf("%f", &v);
    Objeto o[64];
    int m = centros(prob, 0.5f, o, 64);
    printf("%d", m);
    for (int i = 0; i < m; i++) printf(" %.3f %.3f %d", o[i].x, o[i].y, o[i].clase);
    printf("\n");
  }
#elif defined(BANDAS)
  std::vector<float> x(N_VENTANA);
  float b[N_BANDAS];
  for (int k = 0; k < n; k++) {
    for (auto& v : x) scanf("%f", &v);
    bandas(x.data(), b);
    for (int i = 0; i < N_BANDAS; i++) printf("%.6f%c", b[i], i + 1 < N_BANDAS ? ' ' : '\n');
  }
#else
  std::vector<int8_t> ent(RED.n_ent), sal(RED.n_sal), trabajo(2 * RED.tam_max);
  for (int k = 0; k < n; k++) {
    for (auto& v : ent) { int t; scanf("%d", &t); v = int8_t(t); }
    red_int8::inferir(RED, ent.data(), sal.data(), trabajo.data());
    for (int i = 0; i < RED.n_sal; i++) printf("%d%c", sal[i], i + 1 < RED.n_sal ? ' ' : '\n');
  }
  // las pruebas que viajan a la placa también deben coincidir
  int malas = 0;
  for (int k = 0; k < PRUEBAS_N; k++) {
    red_int8::inferir(RED, PRUEBAS_ENT[k], sal.data(), trabajo.data());
    for (int i = 0; i < RED.n_sal; i++) malas += sal[i] != PRUEBAS_SAL[k][i];
  }
  fprintf(stderr, "placa: %d discrepancias\n", malas);
  return malas != 0;
#endif
}
