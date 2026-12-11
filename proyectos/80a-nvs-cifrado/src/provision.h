// Protocolo de provisión por el puerto serie, en C++ sin Arduino
// (lo prueba pytest con g++). Una orden por línea:
//   PON <clave> <valor en hexadecimal>   guarda un secreto
//   LEE <clave>                          dice si existe y su tamaño
//   BORRA <clave>                        lo borra
//   DEMO                                 compara NVS normal y cifrado
//   ESTADO                               arranque seguro y cifrado
// El valor va en hexadecimal para que cualquier byte (espacios,
// comillas, saltos de línea) viaje sin escaparlo.
#pragma once
#include <cctype>
#include <cstddef>
#include <cstdint>
#include <cstring>

enum class TipoOrden { NADA, PON, LEE, BORRA, DEMO, ESTADO, ERROR };

constexpr size_t CLAVE_MAX = 15;   // NVS_KEY_NAME_MAX_SIZE − 1 (nvs.h)
constexpr size_t VALOR_MAX = 256;  // límite propio del libro

struct Orden {
  TipoOrden tipo = TipoOrden::NADA;
  char clave[CLAVE_MAX + 1] = {};
  uint8_t valor[VALOR_MAX] = {};
  size_t n = 0;                    // bytes de valor
  const char* error = "";
};

inline int nibble(char c) {
  if (c >= '0' && c <= '9') return c - '0';
  c = (char)std::tolower((unsigned char)c);
  return (c >= 'a' && c <= 'f') ? c - 'a' + 10 : -1;
}

// Copia la siguiente palabra (hasta espacio o fin) y avanza p.
inline size_t palabra(const char*& p, char* out, size_t max) {
  while (*p == ' ') p++;
  size_t k = 0;
  while (*p && *p != ' ' && *p != '\r' && *p != '\n') {
    if (k < max) out[k] = *p;
    k++;
    p++;
  }
  if (k <= max) out[k] = 0;
  return k;
}

inline bool fallo(Orden& o, const char* motivo) {
  o.tipo = TipoOrden::ERROR;
  o.error = motivo;
  return false;
}

inline bool interpretar(const char* linea, Orden& o) {
  o = Orden{};
  const char* p = linea;
  char verbo[8];
  const size_t nv = palabra(p, verbo, sizeof verbo - 1);
  if (nv == 0) return true;                       // línea vacía
  if (nv >= sizeof verbo) return fallo(o, "orden desconocida");
  if (!strcmp(verbo, "DEMO")) o.tipo = TipoOrden::DEMO;
  else if (!strcmp(verbo, "ESTADO")) o.tipo = TipoOrden::ESTADO;
  else if (!strcmp(verbo, "PON")) o.tipo = TipoOrden::PON;
  else if (!strcmp(verbo, "LEE")) o.tipo = TipoOrden::LEE;
  else if (!strcmp(verbo, "BORRA")) o.tipo = TipoOrden::BORRA;
  else return fallo(o, "orden desconocida");
  if (o.tipo == TipoOrden::DEMO || o.tipo == TipoOrden::ESTADO)
    return true;
  const size_t nc = palabra(p, o.clave, CLAVE_MAX);
  if (nc == 0) return fallo(o, "falta la clave");
  if (nc > CLAVE_MAX) return fallo(o, "clave de más de 15 caracteres");
  for (size_t i = 0; i < nc; i++) {
    const char c = o.clave[i];
    if (!(std::islower((unsigned char)c) ||
          std::isdigit((unsigned char)c) || c == '_'))
      return fallo(o, "clave: solo a-z, 0-9 y _");
  }
  if (o.tipo != TipoOrden::PON) return true;
  while (*p == ' ') p++;
  size_t k = 0;
  for (; p[0] && p[0] != '\r' && p[0] != '\n'; p += 2) {
    const int a = nibble(p[0]), b = p[1] ? nibble(p[1]) : -1;
    if (a < 0 || b < 0) return fallo(o, "valor: hexadecimal par");
    if (k == VALOR_MAX) return fallo(o, "valor de más de 256 B");
    o.valor[k++] = (uint8_t)(a << 4 | b);
  }
  if (k == 0) return fallo(o, "falta el valor");
  o.n = k;
  return true;
}
