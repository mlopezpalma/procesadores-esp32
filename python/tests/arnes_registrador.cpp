// Arnés de PC para test_registrador.py: ejecuta evento.h y
// decision_nodo.h (proyecto 77a) y pasarela.h (77b) con datos de la
// entrada estándar. Primer argumento: decision | pasarela.
#include <cstdio>
#include <cstring>
#include "decision_nodo.h"
#include "pasarela.h"

using namespace registrador;

static void hex(const uint8_t* d, int n) {
  for (int i = 0; i < n; i++) printf("%02x", d[i]);
}

static int leerHex(const char* s, uint8_t* d) {
  int n = 0;
  unsigned v;
  for (; sscanf(s, "%2x", &v) == 1; s += 2) d[n++] = uint8_t(v);
  return n;
}

int main(int argc, char** argv) {
  const char* modo = argc > 1 ? argv[1] : "";
  if (!strcmp(modo, "decision")) {
    // ventanas fueraEsp fueraNiv errorMax rmsMax bat activo ack
    EstadoNodo e;
    Medida m;
    unsigned bat, act;
    int ack;
    while (scanf("%d %d %d %f %f %u %u %d", &m.ventanas,
                 &m.fueraEspectro, &m.fueraNivel, &m.errorMax,
                 &m.rmsMax, &bat, &act, &ack) == 8) {
      m.bateriaMv = uint16_t(bat);
      m.activoMs = uint16_t(act);
      if (despertar(e, m)) {
        hex((const uint8_t*)&e.ev, sizeof e.ev);
        confirmar(e, ack != 0);
      } else {
        printf("-");
      }
      printf("\n");
    }
  } else if (!strcmp(modo, "pasarela")) {
    // r machex datoshex ahora rssi  |  c ahora limite
    Tabla t;
    char op[4], a[64], b[128];
    unsigned ahora, extra;
    while (scanf("%3s", op) == 1) {
      if (op[0] == 'r' &&
          scanf("%63s %127s %u %u", a, b, &ahora, &extra) == 4) {
        uint8_t mac[6], d[64];
        leerHex(a, mac);
        const int n = leerHex(b, d);
        Nodo* x;
        const Resultado r = t.recibir(mac, d, n, ahora, &x);
        char j[200] = "";
        if (r == NUEVO) {
          Evento e;
          memcpy(&e, d, sizeof e);
          jsonEvento(j, sizeof j, e, int(extra) - 256, *x);
        }
        printf("%d %s\n", r, j);
      } else if (op[0] == 'c' && scanf("%u %u", &ahora, &extra) == 2) {
        Nodo* x = t.callado(ahora, extra);
        char nombre[13] = "-";
        if (x) nombreNodo(x->mac, nombre);
        printf("%s\n", nombre);
      }
    }
  }
  return 0;
}
