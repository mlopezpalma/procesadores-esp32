// Codificador del protocolo de líneas de InfluxDB, sin memoria
// dinámica: medida,etiqueta=valor campo=valor marca
// Escapa como pide la documentación de InfluxDB v2: en la medida,
// coma y espacio; en etiquetas y claves, coma, igual y espacio; en
// los textos, comilla doble y barra. Se compila también en el PC
// (tests/arnes_lineas.cpp) para compararlo con el de Python.
#pragma once
#include <cinttypes>
#include <cstdio>
#include <cstring>

template <size_t N = 192>
class Linea {
 public:
  // Medida: lo primero. Vacía la línea anterior.
  void medida(const char* m) {
    n_ = 0;
    buf_[0] = '\0';
    desborda_ = false;
    campos_ = 0;
    escapar(m, ", ");
  }
  void etiqueta(const char* k, const char* v) {   // en orden de clave
    poner(',');
    escapar(k, ",= ");
    poner('=');
    escapar(v, ",= ");
  }
  void campo(const char* k, double v, int decimales) {
    clave(k);
    agregar("%.*f", decimales, v);
  }
  void campoEntero(const char* k, long long v) {
    clave(k);
    agregar("%lldi", v);                 // «i»: entero en InfluxDB
  }
  void campoBool(const char* k, bool v) {
    clave(k);
    agregar("%s", v ? "true" : "false");
  }
  void campoTexto(const char* k, const char* v) {
    clave(k);
    poner('"');
    escapar(v, "\"\\");
    poner('"');
  }
  void marca(uint64_t t) { agregar(" %" PRIu64, t); }

  bool ok() const { return !desborda_ && campos_ > 0; }
  const char* c_str() const { return buf_; }
  size_t largo() const { return n_; }

 private:
  char buf_[N];
  size_t n_ = 0;
  bool desborda_ = false;
  int campos_ = 0;

  void poner(char c) {
    if (n_ + 1 < N) {
      buf_[n_++] = c;
      buf_[n_] = '\0';
    } else {
      desborda_ = true;
    }
  }
  // Copia «t» poniendo \ delante de cada carácter de «especiales».
  void escapar(const char* t, const char* especiales) {
    for (; *t; ++t) {
      if (strchr(especiales, *t)) poner('\\');
      poner(*t);
    }
  }
  // Primer campo: separado por espacio; los demás, por coma.
  void clave(const char* k) {
    poner(campos_++ == 0 ? ' ' : ',');
    escapar(k, ",= ");
    poner('=');
  }
  template <typename... A>
  void agregar(const char* fmt, A... a) {
    int r = snprintf(buf_ + n_, N - n_, fmt, a...);
    if (r < 0 || (size_t)r >= N - n_) {
      desborda_ = true;
      buf_[n_] = '\0';                  // deja la línea como estaba
    } else {
      n_ += r;
    }
  }
};
