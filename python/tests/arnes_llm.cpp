// Arnés de PC para test_llm_cpp.py: prueba con g++ las cabeceras de
// repo/lib/llm_libro que usan los proyectos 71b, 71c, 71e y 71f.
//   arnes sse|sse64 stdin = cuerpo chunked; escribe «evento|datos|T»
//   arnes ordenes   stdin = líneas «nombre valor id ms»; escribe el
//                   resultado de validar() y de Guardian::admitir()
//   arnes wav N FS  escribe la cabecera y la vuelve a leer
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include "llm_libro.h"

template <size_t N>
static int modo_sse() {
  sse::Fragmentado frag;
  sse::LectorSse<N> lec;
  int c;
  while ((c = std::getchar()) != EOF) {
    uint8_t d;
    if (!frag.meter(uint8_t(c), d)) continue;
    if (lec.meter(char(d))) {
      std::printf("%s|%s|%d\n", lec.evento(), lec.datos(),
                  lec.truncado() ? 1 : 0);
      lec.siguiente();
    }
  }
  std::printf("fin=%d error=%d\n", frag.terminado(), frag.error());
  return 0;
}

static int modo_ordenes() {
  ordenes::Guardian g;
  char nombre[32];
  long valor, id;
  unsigned long ms;
  while (std::scanf("%31s %ld %ld %lu", nombre, &valor, &id, &ms) == 4) {
    ordenes::Orden o;
    const char* mal = ordenes::validar(nombre, valor, id, o);
    if (!mal) mal = g.admitir(o, uint32_t(ms));
    std::printf("%s\n", mal ? mal : "ok");
  }
  return 0;
}

static int modo_wav(uint32_t n, uint32_t fs) {
  uint8_t c[wav::CABECERA];
  wav::escribir(c, n, fs);
  for (uint8_t b : c) std::printf("%02x", b);
  wav::Formato f;
  bool ok = wav::leer(c, f);
  std::printf("\n%d %u %u\n", ok, f.fs, f.bytes_datos);
  return 0;
}

int main(int argc, char** argv) {
  if (argc >= 2 && !std::strcmp(argv[1], "sse"))
    return modo_sse<1024>();       // el tamaño de los proyectos
  if (argc >= 2 && !std::strcmp(argv[1], "sse64"))
    return modo_sse<64>();         // búfer pequeño a propósito
  if (argc >= 2 && !std::strcmp(argv[1], "ordenes"))
    return modo_ordenes();
  if (argc >= 4 && !std::strcmp(argv[1], "wav"))
    return modo_wav(std::atoi(argv[2]), std::atoi(argv[3]));
  return 2;
}
