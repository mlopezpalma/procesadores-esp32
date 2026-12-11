// sse_libro.h — lectura de una respuesta HTTP en flujo (capítulo 71).
// Dos piezas que reciben un byte cada vez y no dependen de Arduino,
// para probarlas con g++ en el PC:
//  - Fragmentado: quita la codificación «Transfer-Encoding: chunked»
//    (RFC 9112, apartado 7.1): tamaño en hexadecimal, CRLF, datos,
//    CRLF..., y un trozo de tamaño 0 al final.
//  - LectorSse: junta líneas «event:» y «data:» y entrega un evento
//    al llegar la línea vacía (formato server-sent events de WHATWG).
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace sse {

class Fragmentado {
 public:
  // Mete un byte del cuerpo. Devuelve true si sale un byte de datos
  // en «dato». Tras el trozo de tamaño 0, terminado() es true.
  bool meter(uint8_t c, uint8_t& dato) {
    switch (estado_) {
      case TAM:
        if (c == '\r') { estado_ = TAM_LF; return false; }
        if (c == ';') { estado_ = EXTENSION; return false; }
        resto_ = resto_ * 16 + hex(c);
        return false;
      case EXTENSION:                  // «;nombre=valor»: se ignora
        if (c == '\r') estado_ = TAM_LF;
        return false;
      case TAM_LF:
        estado_ = resto_ ? DATOS : FIN;
        return false;
      case DATOS:
        dato = c;
        if (--resto_ == 0) estado_ = DATOS_CR;
        return true;
      case DATOS_CR:
        estado_ = DATOS_LF;
        return false;
      case DATOS_LF:
        estado_ = TAM;
        return false;
      case FIN:
        return false;
    }
    return false;
  }
  bool terminado() const { return estado_ == FIN; }
  bool error() const { return mal_; }

 private:
  enum Estado {
    TAM, EXTENSION, TAM_LF, DATOS, DATOS_CR, DATOS_LF, FIN
  };
  int hex(uint8_t c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    mal_ = true;
    return 0;
  }
  Estado estado_ = TAM;
  size_t resto_ = 0;
  bool mal_ = false;
};

// N = bytes máximos de «data» en un evento. Un evento más largo se
// marca como truncado y se entrega igual, para que el programa lo
// cuente y no lo interprete.
template <size_t N = 1024>
class LectorSse {
 public:
  // Devuelve true cuando hay un evento completo en evento()/datos().
  bool meter(char c) {
    if (c == '\r') return false;           // admite CRLF y LF
    if (c != '\n') {
      if (nl_ < sizeof(linea_) - 1) linea_[nl_++] = c;
      else larga_ = true;
      return false;
    }
    linea_[nl_] = '\0';
    bool hay = false;
    if (nl_ == 0) {                        // línea vacía: fin de evento
      hay = nd_ > 0 || ne_ > 0;
      if (hay) listo_ = true;
    } else if (linea_[0] != ':') {         // «:» empieza un comentario
      campo();
    }
    nl_ = 0;
    return hay;
  }
  // Tras usar un evento, llama a siguiente() antes de seguir.
  void siguiente() {
    ne_ = nd_ = 0;
    evento_[0] = datos_[0] = '\0';
    truncado_ = larga_ = listo_ = false;
  }
  const char* evento() const { return ne_ ? evento_ : "message"; }
  const char* datos() const { return datos_; }
  bool truncado() const { return truncado_; }

 private:
  void campo() {
    const char* v = strchr(linea_, ':');
    size_t nc = v ? size_t(v - linea_) : nl_;
    v = v ? v + 1 : linea_ + nl_;
    if (*v == ' ') v++;                    // un espacio tras «:» sobra
    if (nc == 5 && strncmp(linea_, "event", 5) == 0) {
      strncpy(evento_, v, sizeof(evento_) - 1);
      evento_[sizeof(evento_) - 1] = '\0';
      ne_ = strlen(evento_);
    } else if (nc == 4 && strncmp(linea_, "data", 4) == 0) {
      if (nd_) anadir("\n");               // varias «data» se unen
      anadir(v);
      if (larga_) truncado_ = true;
    }
  }
  void anadir(const char* s) {
    size_t n = strlen(s);
    if (nd_ + n >= N) { n = N - 1 - nd_; truncado_ = true; }
    memcpy(datos_ + nd_, s, n);
    nd_ += n;
    datos_[nd_] = '\0';
  }
  char linea_[N + 16];
  size_t nl_ = 0;
  char evento_[32] = "";
  size_t ne_ = 0;
  char datos_[N] = "";
  size_t nd_ = 0;
  bool truncado_ = false, larga_ = false, listo_ = false;
};

}  // namespace sse
