// Visión artificial clásica para el capítulo 67: histograma, umbral
// de Otsu, media 3x3, Sobel, diferencia de fotogramas, manchas con su
// centroide, seguimiento de un color y seguidor de línea.
// C++17 sin Arduino: las pruebas lo compilan con g++ en el PC y lo
// comparan con python/vision/algoritmos.py sobre las mismas imágenes.
// Imágenes de 8 bits por píxel, fila a fila (índice = y * ancho + x).
#pragma once
#include <cstdint>
#include <cstdlib>
#include <cstring>

namespace vision {

// Cuenta cuántos píxeles hay de cada nivel de gris (0-255).
inline void histograma(const uint8_t* img, int n, uint32_t h[256]) {
  memset(h, 0, 256 * sizeof(uint32_t));
  for (int i = 0; i < n; i++) {
    h[img[i]]++;
  }
}

// Umbral de Otsu: el t que maximiza la varianza entre las clases
// [0, t] y [t+1, 255]. Con d = N·S0 - w0·ST, la varianza entre clases
// vale d² / (N²·w0·w1); N² es común y no cambia el máximo.
inline int umbralOtsu(const uint32_t h[256]) {
  int64_t n = 0, sumaT = 0;
  for (int k = 0; k < 256; k++) {
    n += h[k];
    sumaT += int64_t(k) * h[k];
  }
  int64_t w0 = 0, suma0 = 0;
  double mejor = -1.0;
  int t = 0;
  for (int k = 0; k < 255; k++) {
    w0 += h[k];
    suma0 += int64_t(k) * h[k];
    int64_t w1 = n - w0;
    if (w0 == 0 || w1 == 0) {
      continue;
    }
    double d = double(n * suma0 - w0 * sumaT);
    double v = d * d / double(w0 * w1);
    if (v > mejor) {                  // el primer máximo, si hay empate
      mejor = v;
      t = k;
    }
  }
  return t;
}

// Binariza: 255 si el píxel es mayor que t; 0 si no.
inline void umbralizar(const uint8_t* in, uint8_t* out, int n, int t) {
  for (int i = 0; i < n; i++) {
    out[i] = in[i] > t ? 255 : 0;
  }
}

// Media 3x3 con redondeo; el borde se copia tal cual.
inline void media3x3(const uint8_t* in, uint8_t* out, int w, int h) {
  memcpy(out, in, size_t(w) * h);
  for (int y = 1; y < h - 1; y++) {
    const uint8_t* a = in + (y - 1) * w;   // fila de arriba
    const uint8_t* b = in + y * w;
    const uint8_t* c = in + (y + 1) * w;   // fila de abajo
    for (int x = 1; x < w - 1; x++) {
      int s = a[x - 1] + a[x] + a[x + 1] + b[x - 1] + b[x] + b[x + 1] +
              c[x - 1] + c[x] + c[x + 1];
      out[y * w + x] = uint8_t((s + 4) / 9);
    }
  }
}

// Sobel: |Gx| + |Gy| saturado a 255; el borde queda a 0.
inline void sobel(const uint8_t* in, uint8_t* out, int w, int h) {
  memset(out, 0, size_t(w) * h);
  for (int y = 1; y < h - 1; y++) {
    const uint8_t* a = in + (y - 1) * w;
    const uint8_t* b = in + y * w;
    const uint8_t* c = in + (y + 1) * w;
    for (int x = 1; x < w - 1; x++) {
      int gx = (a[x + 1] + 2 * b[x + 1] + c[x + 1]) -
               (a[x - 1] + 2 * b[x - 1] + c[x - 1]);
      int gy = (c[x - 1] + 2 * c[x] + c[x + 1]) -
               (a[x - 1] + 2 * a[x] + a[x + 1]);
      int g = abs(gx) + abs(gy);
      out[y * w + x] = uint8_t(g > 255 ? 255 : g);
    }
  }
}

// Diferencia de fotogramas: máscara 255 donde |a - b| > umbral.
// Devuelve cuántos píxeles han cambiado.
inline int diferencia(const uint8_t* a, const uint8_t* b,
                      uint8_t* mascara, int n, int umbral) {
  int cambios = 0;
  for (int i = 0; i < n; i++) {
    bool c = abs(int(a[i]) - int(b[i])) > umbral;
    mascara[i] = c ? 255 : 0;
    cambios += c;
  }
  return cambios;
}

// Una mancha (blob): píxeles de la máscara unidos por sus 4 vecinos.
struct Mancha {
  int area;
  int xmin, ymin, xmax, ymax;
  int64_t sumaX, sumaY;               // centroide = suma / área
  float cx() const { return float(sumaX) / float(area); }
  float cy() const { return float(sumaY) / float(area); }
};

// Raíz de una etiqueta, acortando el camino (unión-búsqueda).
inline uint16_t raiz(uint16_t* padre, uint16_t e) {
  while (padre[e] != e) {
    padre[e] = padre[padre[e]];
    e = padre[e];
  }
  return e;
}

// Etiquetado en dos pasadas con conectividad 4. etiquetas: w·h
// valores; padre: maxEtiquetas (<= 32768) valores. Devuelve las
// manchas de área >= areaMin en el orden de su primer píxel (de
// arriba abajo y de izquierda a derecha), o -1 si faltan etiquetas.
// Si hay más de maxManchas grupos, los últimos se pierden antes de
// filtrar por área: con maxManchas = maxEtiquetas no se pierde nada.
inline int manchas(const uint8_t* mascara, int w, int h,
                   uint16_t* etiquetas, uint16_t* padre,
                   int maxEtiquetas, Mancha* salida, int maxManchas,
                   int areaMin) {
  int siguiente = 1;                  // la etiqueta 0 es el fondo
  padre[0] = 0;
  for (int y = 0; y < h; y++) {       // 1.ª pasada: provisionales
    for (int x = 0; x < w; x++) {
      int i = y * w + x;
      if (!mascara[i]) {
        etiquetas[i] = 0;
        continue;
      }
      uint16_t iz = x > 0 ? etiquetas[i - 1] : 0;
      uint16_t ar = y > 0 ? etiquetas[i - w] : 0;
      if (!iz && !ar) {
        if (siguiente >= maxEtiquetas) {
          return -1;
        }
        padre[siguiente] = uint16_t(siguiente);
        etiquetas[i] = uint16_t(siguiente++);
      } else if (iz && ar) {
        uint16_t ri = raiz(padre, iz), ra = raiz(padre, ar);
        uint16_t m = ri < ra ? ri : ra;
        padre[ri] = m;                // une las dos: queda la menor
        padre[ra] = m;
        etiquetas[i] = m;
      } else {
        etiquetas[i] = iz ? iz : ar;
      }
    }
  }
  // padre[e] <= e siempre, y la raíz es la menor etiqueta del grupo,
  // la de su primer píxel: numerar las raíces por orden da el orden de
  // lectura. Al llegar a e, su padre ya tiene el índice definitivo.
  int n = 0;
  for (int e = 1; e < siguiente; e++) {
    if (padre[e] == e) {
      padre[e] = uint16_t(0x8000 | n++);   // marca: índice de mancha
    } else {
      padre[e] = padre[padre[e]];
    }
  }
  if (n > maxManchas) {
    n = maxManchas;
  }
  for (int k = 0; k < n; k++) {
    salida[k] = Mancha{0, w, h, -1, -1, 0, 0};
  }
  for (int y = 0; y < h; y++) {       // 2.ª pasada: área, caja y sumas
    for (int x = 0; x < w; x++) {
      uint16_t e = etiquetas[y * w + x];
      if (!e) {
        continue;
      }
      int k = padre[e] & 0x7FFF;
      if (k >= n) {
        continue;
      }
      Mancha& m = salida[k];
      m.area++;
      m.sumaX += x;
      m.sumaY += y;
      if (x < m.xmin) m.xmin = x;
      if (x > m.xmax) m.xmax = x;
      if (y < m.ymin) m.ymin = y;
      if (y > m.ymax) m.ymax = y;
    }
  }
  int quedan = 0;                     // fuera las manchas pequeñas
  for (int k = 0; k < n; k++) {
    if (salida[k].area >= areaMin) {
      salida[quedan++] = salida[k];
    }
  }
  return quedan;
}

// Matiz (0-359), saturación y valor (0-255) en enteros.
struct Hsv {
  int h, s, v;
};

inline Hsv aHsv(int r, int g, int b) {
  int mx = r > g ? (r > b ? r : b) : (g > b ? g : b);
  int mn = r < g ? (r < b ? r : b) : (g < b ? g : b);
  int d = mx - mn;
  Hsv o{0, mx ? 255 * d / mx : 0, mx};
  if (d == 0) {
    return o;
  }
  // Numeradores siempre >= 0: la división entera es igual en C++ y
  // en Python.
  if (mx == r) {
    o.h = (60 * (g - b) + 360 * d) / d % 360;
  } else if (mx == g) {
    o.h = (60 * (b - r) + 120 * d) / d;
  } else {
    o.h = (60 * (r - g) + 240 * d) / d;
  }
  return o;
}

// Rango de color: matiz de hMin a hMax (si hMin > hMax, da la vuelta
// por el 0, como el rojo) y saturación y valor mínimos.
struct RangoColor {
  int hMin, hMax, sMin, vMin;
};

// RGB565 como lo entrega la cámara (byte alto primero) -> máscara.
inline int mascaraColor(const uint8_t* rgb565, int n,
                        const RangoColor& c, uint8_t* mascara) {
  int cuenta = 0;
  for (int i = 0; i < n; i++) {
    int p = (rgb565[2 * i] << 8) | rgb565[2 * i + 1];
    int r5 = p >> 11, g6 = (p >> 5) & 63, b5 = p & 31;
    int r = (r5 << 3) | (r5 >> 2);     // 5 y 6 bits -> 8 bits
    int g = (g6 << 2) | (g6 >> 4);
    int b = (b5 << 3) | (b5 >> 2);
    Hsv x = aHsv(r, g, b);
    bool enMatiz = c.hMin <= c.hMax
                       ? (x.h >= c.hMin && x.h <= c.hMax)
                       : (x.h >= c.hMin || x.h <= c.hMax);
    bool si = enMatiz && x.s >= c.sMin && x.v >= c.vMin;
    mascara[i] = si ? 255 : 0;
    cuenta += si;
  }
  return cuenta;
}

// Seguidor de línea: la franja inferior se parte en nBandas bandas
// horizontales; en cada una se suman las x de los píxeles más oscuros
// que el umbral (línea negra sobre suelo claro).
struct Banda {
  int cuenta;
  int64_t sumaX;
};

inline void bandasLinea(const uint8_t* gris, int w, int h, int filas,
                        int nBandas, int umbral, Banda* bandas) {
  int alto = filas / nBandas;
  for (int k = 0; k < nBandas; k++) {   // banda 0 = la más cercana
    bandas[k] = Banda{0, 0};
    int y1 = h - k * alto;               // de y1 - alto a y1 - 1
    for (int y = y1 - alto; y < y1; y++) {
      const uint8_t* fila = gris + y * w;
      for (int x = 0; x < w; x++) {
        if (fila[x] < umbral) {
          bandas[k].cuenta++;
          bandas[k].sumaX += x;
        }
      }
    }
  }
}

// Error de la banda en [-1, 1]: -1 = línea en el borde izquierdo.
inline float errorBanda(const Banda& b, int w) {
  if (b.cuenta == 0) {
    return 0.0f;
  }
  float cx = float(b.sumaX) / float(b.cuenta);
  return (2.0f * cx - float(w - 1)) / float(w - 1);
}

}  // namespace vision
