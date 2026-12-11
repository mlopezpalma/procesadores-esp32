// Arnés de la solución 67-e7: lee un PGM binario y escribe su apertura.
#include <cstdio>
#include <vector>
#include "morfologia.h"

int main(int argc, char** argv) {
  if (argc < 3) return 1;
  FILE* f = std::fopen(argv[1], "rb");
  int w, h, m;
  if (!f || std::fscanf(f, "P5 %d %d %d", &w, &h, &m) != 3) return 2;
  std::fgetc(f);
  std::vector<uint8_t> a(size_t(w) * h), b(a.size()), t(a.size());
  if (std::fread(a.data(), 1, a.size(), f) != a.size()) return 3;
  std::fclose(f);
  vision::apertura(a.data(), b.data(), t.data(), w, h);
  FILE* g = std::fopen(argv[2], "wb");
  std::fprintf(g, "P5\n%d %d\n255\n", w, h);
  std::fwrite(b.data(), 1, b.size(), g);
  std::fclose(g);
  return 0;
}
