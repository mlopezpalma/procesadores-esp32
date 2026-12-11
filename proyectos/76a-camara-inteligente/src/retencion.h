// retencion.h — qué carpetas de fotos han caducado.
// Las fotos van en /eventos/AAAAMMDD/; una carpeta caduca cuando han
// pasado más de diasMax días desde su fecha. El art. 22.3 de la
// LOPDGDD fija un máximo de un mes para la videovigilancia; el
// programa usa menos (ver el capítulo). Sin Arduino: se prueba en el
// PC contra python/vigilancia/retencion.py.
#pragma once
#include <stdint.h>

namespace vigilancia {

// Días desde el 1-1-1970 de una fecha del calendario gregoriano
// (algoritmo «days_from_civil» de H. Hinnant, de dominio público).
inline int32_t diasDesdeCivil(int32_t a, int32_t m, int32_t d) {
  a -= m <= 2;
  const int32_t era = (a >= 0 ? a : a - 399) / 400;
  const int32_t ade = a - era * 400;                      // [0, 399]
  const int32_t dda = (153 * (m + (m > 2 ? -3 : 9)) + 2) / 5 + d - 1;
  const int32_t dde = ade * 365 + ade / 4 - ade / 100 + dda;
  return era * 146097 + dde - 719468;
}

// «20261203» → días desde 1970; −1 si el nombre no es una fecha.
inline int32_t diasDeCarpeta(const char* nombre) {
  int32_t v[3] = {0, 0, 0};
  const int largo[3] = {4, 2, 2};
  const char* c = nombre;
  for (int k = 0; k < 3; k++)
    for (int i = 0; i < largo[k]; i++, c++) {
      if (*c < '0' || *c > '9') return -1;
      v[k] = v[k] * 10 + (*c - '0');
    }
  if (*c != '\0' || v[1] < 1 || v[1] > 12 || v[2] < 1 || v[2] > 31)
    return -1;
  return diasDesdeCivil(v[0], v[1], v[2]);
}

// true si la carpeta tiene más de diasMax días el día «hoy».
// Las carpetas con nombre que no es fecha no se tocan nunca.
inline bool caducada(const char* nombre, int32_t hoy, int diasMax) {
  const int32_t dia = diasDeCarpeta(nombre);
  return dia >= 0 && hoy - dia > diasMax;
}

}  // namespace vigilancia
