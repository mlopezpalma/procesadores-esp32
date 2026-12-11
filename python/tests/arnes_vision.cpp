// Arnés de pruebas del capítulo 67: ejecuta vision.h (proyecto 67a)
// en el PC sobre imágenes PGM/PPM e imprime los resultados en texto
// para que test_vision.py los compare con python/vision/algoritmos.py.
//   arnes hist IMG                      -> 256 cuentas y el umbral Otsu
//   arnes umbral IMG T SAL | media IMG SAL | sobel IMG SAL
//   arnes dif A B UMBRAL SAL            -> píxeles cambiados
//   arnes manchas IMG T AREA_MIN        -> una mancha por línea
//   arnes color PPM HMIN HMAX SMIN VMIN AREA_MIN
//   arnes linea IMG FILAS BANDAS UMBRAL
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>

#include "vision.h"

struct Img {
  int w = 0, h = 0, canales = 1;
  std::vector<uint8_t> p;
};

static Img leer(const char* ruta) {
  Img im;
  FILE* f = std::fopen(ruta, "rb");
  if (!f) {
    std::exit(2);
  }
  char tipo[3] = {0};
  int maximo = 0;
  if (std::fscanf(f, "%2s %d %d %d", tipo, &im.w, &im.h, &maximo) != 4) {
    std::exit(3);
  }
  std::fgetc(f);                       // el blanco tras el máximo
  im.canales = tipo[1] == '6' ? 3 : 1;
  im.p.resize(size_t(im.w) * im.h * im.canales);
  if (std::fread(im.p.data(), 1, im.p.size(), f) != im.p.size()) {
    std::exit(4);
  }
  std::fclose(f);
  return im;
}

static void escribir(const char* ruta, const uint8_t* p, int w, int h) {
  FILE* f = std::fopen(ruta, "wb");
  std::fprintf(f, "P5\n%d %d\n255\n", w, h);
  std::fwrite(p, 1, size_t(w) * h, f);
  std::fclose(f);
}

static void listar(const uint8_t* mascara, int w, int h, int areaMin) {
  std::vector<uint16_t> etiquetas(size_t(w) * h), padre(32768);
  std::vector<vision::Mancha> m(8192);
  int n = vision::manchas(mascara, w, h, etiquetas.data(), padre.data(),
                          32768, m.data(), 8192, areaMin);
  std::printf("%d\n", n);
  for (int k = 0; k < n; k++) {
    std::printf("%d %d %d %d %d %lld %lld\n", m[k].area, m[k].xmin,
                m[k].ymin, m[k].xmax, m[k].ymax, (long long)m[k].sumaX,
                (long long)m[k].sumaY);
  }
}

int main(int argc, char** argv) {
  if (argc < 3) {
    return 1;
  }
  std::string orden = argv[1];
  Img im = leer(argv[2]);
  int n = im.w * im.h;
  std::vector<uint8_t> sal(static_cast<size_t>(n));
  if (orden == "hist") {
    uint32_t h[256];
    vision::histograma(im.p.data(), n, h);
    for (int k = 0; k < 256; k++) {
      std::printf("%u ", h[k]);
    }
    std::printf("\n%d\n", vision::umbralOtsu(h));
  } else if (orden == "umbral") {
    vision::umbralizar(im.p.data(), sal.data(), n, std::atoi(argv[3]));
    escribir(argv[4], sal.data(), im.w, im.h);
  } else if (orden == "media") {
    vision::media3x3(im.p.data(), sal.data(), im.w, im.h);
    escribir(argv[3], sal.data(), im.w, im.h);
  } else if (orden == "sobel") {
    vision::sobel(im.p.data(), sal.data(), im.w, im.h);
    escribir(argv[3], sal.data(), im.w, im.h);
  } else if (orden == "dif") {
    Img b = leer(argv[3]);
    int c = vision::diferencia(im.p.data(), b.p.data(), sal.data(), n,
                               std::atoi(argv[4]));
    escribir(argv[5], sal.data(), im.w, im.h);
    std::printf("%d\n", c);
  } else if (orden == "manchas") {
    vision::umbralizar(im.p.data(), sal.data(), n, std::atoi(argv[3]));
    listar(sal.data(), im.w, im.h, std::atoi(argv[4]));
  } else if (orden == "color") {
    std::vector<uint8_t> rgb565(static_cast<size_t>(n) * 2);
    for (int i = 0; i < n; i++) {      // RGB888 -> RGB565, byte alto 1.º
      int r = im.p[3 * i], g = im.p[3 * i + 1], b = im.p[3 * i + 2];
      int p = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3);
      rgb565[2 * i] = uint8_t(p >> 8);
      rgb565[2 * i + 1] = uint8_t(p & 255);
    }
    vision::RangoColor c{std::atoi(argv[3]), std::atoi(argv[4]),
                         std::atoi(argv[5]), std::atoi(argv[6])};
    int cuenta = vision::mascaraColor(rgb565.data(), n, c, sal.data());
    std::printf("%d\n", cuenta);
    listar(sal.data(), im.w, im.h, std::atoi(argv[7]));
  } else if (orden == "linea") {
    int bandas = std::atoi(argv[4]);
    std::vector<vision::Banda> b(static_cast<size_t>(bandas));
    vision::bandasLinea(im.p.data(), im.w, im.h, std::atoi(argv[3]),
                        bandas, std::atoi(argv[5]), b.data());
    for (auto& x : b) {
      std::printf("%d %lld %.6f\n", x.cuenta, (long long)x.sumaX,
                  vision::errorBanda(x, im.w));
    }
  } else {
    return 1;
  }
  return 0;
}
