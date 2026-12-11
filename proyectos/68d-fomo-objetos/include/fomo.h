// fomo.h — de la rejilla de probabilidades de FOMO a los centros.
// Igual que python/tinyml/fomo.py: las celdas vecinas (arriba, abajo,
// izquierda, derecha) de la misma clase con probabilidad ≥ umbral
// forman un objeto, y su centro es la media de los centros de sus
// celdas, en píxeles. La clase 0 es el fondo.
#pragma once
#include <stdint.h>

constexpr int REJILLA = 12, CLASES = 3, CELDA = 8;

struct Objeto {
  float x, y, p;
  int clase;
};

// prob[fila][columna][clase]; devuelve cuántos objetos dejó en 'sal'
inline int centros(const float prob[REJILLA][REJILLA][CLASES],
                   float umbral, Objeto* sal, int max_obj) {
  int clase[REJILLA][REJILLA];
  float pmax[REJILLA][REJILLA];
  bool visto[REJILLA][REJILLA] = {};
  for (int i = 0; i < REJILLA; i++)
    for (int j = 0; j < REJILLA; j++) {
      int c = 1;
      for (int k = 2; k < CLASES; k++)
        if (prob[i][j][k] > prob[i][j][c]) c = k;
      clase[i][j] = c;
      pmax[i][j] = prob[i][j][c];
    }
  int n = 0;
  int pila[REJILLA * REJILLA][2];
  for (int i = 0; i < REJILLA; i++)
    for (int j = 0; j < REJILLA; j++) {
      if (pmax[i][j] < umbral || visto[i][j] || n == max_obj) continue;
      int arriba = 0, celdas = 0;
      float sx = 0, sy = 0, p = 0;
      pila[arriba][0] = i;
      pila[arriba][1] = j;
      arriba++;
      visto[i][j] = true;
      while (arriba) {  // relleno por inundación
        arriba--;
        int a = pila[arriba][0], b = pila[arriba][1];
        sx += b;
        sy += a;
        celdas++;
        if (pmax[a][b] > p) p = pmax[a][b];
        const int d[4][2] = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}};
        for (auto& v : d) {
          int u = a + v[0], w = b + v[1];
          if (u < 0 || u >= REJILLA || w < 0 || w >= REJILLA) continue;
          if (visto[u][w] || pmax[u][w] < umbral ||
              clase[u][w] != clase[i][j])
            continue;
          visto[u][w] = true;
          pila[arriba][0] = u;
          pila[arriba][1] = w;
          arriba++;
        }
      }
      sal[n++] = {(sx / celdas + 0.5f) * CELDA,
                  (sy / celdas + 0.5f) * CELDA, p, clase[i][j]};
    }
  return n;
}
