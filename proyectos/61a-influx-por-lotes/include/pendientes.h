// Búfer de lotes pendientes en LittleFS: si InfluxDB no contesta,
// el lote se añade a /pendientes.lp con sus marcas de tiempo
// originales. Al volver la red se manda el archivo entero en una
// sola petición, leyéndolo de la flash a trozos (sin copiarlo a
// RAM), y se borra solo si InfluxDB responde 204.
#pragma once
#include <LittleFS.h>

namespace pendientes {

constexpr const char* RUTA = "/pendientes.lp";
constexpr size_t MAXIMO = 64 * 1024;   // bytes: el resto se pierde
inline uint32_t perdidas = 0;          // líneas que no cupieron

inline size_t tamano() {
  if (!LittleFS.exists(RUTA)) return 0;   // sin aviso de «no existe»
  File f = LittleFS.open(RUTA, "r");
  size_t n = f ? f.size() : 0;
  f.close();
  return n;
}

// Añade un lote (líneas terminadas en \n). false si no cabe.
inline bool guardar(const String& lote, uint32_t lineas) {
  if (tamano() + lote.length() > MAXIMO) {
    perdidas += lineas;
    return false;
  }
  File f = LittleFS.open(RUTA, "a");
  if (!f) return false;
  bool ok = f.print(lote) == lote.length();
  f.close();
  return ok;
}

inline void borrar() { LittleFS.remove(RUTA); }

}  // namespace pendientes
