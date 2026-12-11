// imagen.h — zonas de privacidad y reducción a la entrada de la red.
// Sin Arduino: se prueba en el PC contra python/vigilancia/imagen.py.
// Las zonas se tapan en la imagen de la cámara ANTES de analizarla
// y de guardarla: lo que cae dentro no llega a ninguna parte.
#pragma once
#include <stdint.h>

namespace vigilancia {

struct Zona {           // rectángulo en píxeles de la imagen original
  int x, y, w, h;
};

// Pone a «valor» los píxeles de cada zona (recortada a la imagen).
// Devuelve cuántos píxeles distintos quedan tapados.
inline int enmascarar(uint8_t* img, int ancho, int alto,
                      const Zona* zonas, int nZonas,
                      uint8_t valor = 0) {
  int tapados = 0;
  for (int f = 0; f < alto; f++) {
    for (int c = 0; c < ancho; c++) {
      for (int z = 0; z < nZonas; z++) {
        const Zona& r = zonas[z];
        if (c >= r.x && c < r.x + r.w && f >= r.y && f < r.y + r.h) {
          img[f * ancho + c] = valor;
          tapados++;
          break;
        }
      }
    }
  }
  return tapados;
}

// Recorta el cuadrado central y lo reduce a lado × lado haciendo la
// media de cada bloque (de 2 o 3 píxeles de lado si se pasa de 240
// a 96). Media entera truncada: igual en C++ y en Python.
inline void reducir(const uint8_t* src, int ancho, int alto,
                    uint8_t* dst, int lado) {
  const int s = ancho < alto ? ancho : alto;
  const int x0 = (ancho - s) / 2, y0 = (alto - s) / 2;
  for (int i = 0; i < lado; i++) {
    const int f0 = y0 + i * s / lado, f1 = y0 + (i + 1) * s / lado;
    for (int j = 0; j < lado; j++) {
      const int c0 = x0 + j * s / lado, c1 = x0 + (j + 1) * s / lado;
      uint32_t suma = 0;
      for (int f = f0; f < f1; f++)
        for (int c = c0; c < c1; c++) suma += src[f * ancho + c];
      const uint32_t n = uint32_t((f1 - f0) * (c1 - c0));
      dst[i * lado + j] = uint8_t(suma / n);
    }
  }
}

}  // namespace vigilancia
