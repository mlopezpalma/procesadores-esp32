// Capítulo 67, ejercicio 7: erosión, dilatación y apertura 3x3 de una
// máscara binaria (0 o 255), en el estilo de vision.h.
// Erosión: 255 solo si los 9 píxeles del entorno son 255 (borde a 0).
// Dilatación: 255 si alguno de los vecinos que existen es 255.
// Apertura = dilatar(erosionar(m)): borra manchas de menos de 3x3 y
// deja las grandes casi como estaban.
#pragma once
#include <cstdint>

namespace vision {

inline void erosionar(const uint8_t* in, uint8_t* out, int w, int h) {
  for (int y = 0; y < h; y++) {
    for (int x = 0; x < w; x++) {
      bool todo = y > 0 && y < h - 1 && x > 0 && x < w - 1;
      for (int dy = -1; todo && dy <= 1; dy++) {
        for (int dx = -1; todo && dx <= 1; dx++) {
          todo = in[(y + dy) * w + x + dx] != 0;
        }
      }
      out[y * w + x] = todo ? 255 : 0;
    }
  }
}

inline void dilatar(const uint8_t* in, uint8_t* out, int w, int h) {
  for (int y = 0; y < h; y++) {
    for (int x = 0; x < w; x++) {
      bool alguno = false;
      for (int dy = -1; !alguno && dy <= 1; dy++) {
        for (int dx = -1; !alguno && dx <= 1; dx++) {
          int yy = y + dy, xx = x + dx;
          alguno = yy >= 0 && yy < h && xx >= 0 && xx < w &&
                   in[yy * w + xx] != 0;
        }
      }
      out[y * w + x] = alguno ? 255 : 0;
    }
  }
}

// tmp: búfer auxiliar de w·h bytes.
inline void apertura(const uint8_t* in, uint8_t* out, uint8_t* tmp,
                     int w, int h) {
  erosionar(in, tmp, w, h);
  dilatar(tmp, out, w, h);
}

}  // namespace vision
