// Arnés de PC para test_vigilancia.py: ejecuta decision.h, imagen.h,
// retencion.h y protocolo.h del proyecto 76a con datos de la entrada
// estándar. Primer argumento: decision | imagen | retencion | json.
#include <cstdio>
#include <cstring>
#include <vector>
#include "decision.h"
#include "imagen.h"
#include "protocolo.h"
#include "retencion.h"

using namespace vigilancia;

int main(int argc, char** argv) {
  const char* modo = argc > 1 ? argv[1] : "";
  if (!strcmp(modo, "decision")) {      // t p armada privada
    Decision d;
    unsigned t;
    float p;
    int armada, privada;
    while (scanf("%u %f %d %d", &t, &p, &armada, &privada) == 4) {
      const int a = d.paso({t, p, armada != 0, privada != 0});
      printf("%d %u %d\n", a, d.evento(), d.fotos());
    }
  } else if (!strcmp(modo, "imagen")) {  // w h nz zonas… píxeles
    int w, h, nz;
    if (scanf("%d %d %d", &w, &h, &nz) != 3) return 1;
    std::vector<Zona> z(nz);
    for (auto& r : z)
      if (scanf("%d %d %d %d", &r.x, &r.y, &r.w, &r.h) != 4) return 1;
    std::vector<uint8_t> img(w * h);
    for (auto& v : img) {
      int x;
      if (scanf("%d", &x) != 1) return 1;
      v = uint8_t(x);
    }
    printf("%d\n", enmascarar(img.data(), w, h, z.data(), nz));
    uint8_t red[96 * 96];
    reducir(img.data(), w, h, red, 96);
    for (int i = 0; i < 96 * 96; i++) printf("%d\n", red[i]);
  } else if (!strcmp(modo, "retencion")) {  // nombre hoy dias
    char nombre[32];
    int hoy, dias;
    while (scanf("%31s %d %d", nombre, &hoy, &dias) == 3)
      printf("%d %d\n", diasDeCarpeta(nombre),
             caducada(nombre, hoy, dias) ? 1 : 0);
  } else if (!strcmp(modo, "json")) {  // evento tipo t p fotos dur
    unsigned ev, t, dur;
    char tipo[16];
    float p;
    int fotos;
    char b[200];
    while (scanf("%u %15s %u %f %d %u", &ev, tipo, &t, &p, &fotos,
                 &dur) == 6) {
      jsonEvento(b, sizeof b, ev, tipo, t, p, fotos, dur);
      puts(b);
    }
  }
  return 0;
}
