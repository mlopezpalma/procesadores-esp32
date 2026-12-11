// decision.h — cuándo empieza y acaba un evento y cuándo hay foto.
// No usa nada de Arduino: se compila igual en la placa y en el PC
// (python/tests/arnes_vigilancia.cpp), donde se compara con
// python/vigilancia/decision.py.
//   - Empieza un evento si k de las n últimas imágenes superan
//     umbralAlto (un falso positivo suelto no basta).
//   - Mientras dura, la persona «sigue» si p >= umbralBajo
//     (histéresis); acaba tras finMs sin verla.
//   - Fotos: una al empezar y otra cada entreFotosMs con p alto,
//     hasta maxFotos por evento (minimizar datos).
//   - Desarmada o en modo privado no se decide nada; si había un
//     evento abierto, se cierra.
#pragma once
#include <stdint.h>

namespace vigilancia {

struct Parametros {
  float umbralAlto = 0.60f;
  float umbralBajo = 0.40f;
  int k = 3;                     // imágenes por encima...
  int n = 5;                     // ...de las n últimas (n <= 32)
  uint32_t finMs = 5000;
  uint32_t entreFotosMs = 2000;
  int maxFotos = 5;
};

struct Entrada {
  uint32_t t;                    // ms desde el arranque
  float p;                       // probabilidad de persona, 0…1
  bool armada;
  bool privada;                  // interruptor de privacidad
};

enum Accion : uint8_t { NADA = 0, INICIO = 1, FOTO = 2, FIN = 4 };

class Decision {
 public:
  explicit Decision(const Parametros& par = Parametros()) : p_(par) {}

  uint8_t paso(const Entrada& e) {
    if (e.privada || !e.armada) {
      ventana_ = 0;
      return cerrar();
    }
    const uint32_t mascara = p_.n >= 32 ? 0xFFFFFFFFu
                                        : (1u << p_.n) - 1u;
    ventana_ = ((ventana_ << 1) | (e.p >= p_.umbralAlto ? 1u : 0u)) &
               mascara;
    if (!activo_) {
      if (bits(ventana_) < p_.k) return NADA;
      activo_ = true;
      evento_++;
      tInicio_ = tPersona_ = tFoto_ = e.t;
      fotos_ = 1;
      return INICIO | FOTO;
    }
    uint8_t a = NADA;
    if (e.p >= p_.umbralBajo) tPersona_ = e.t;
    if (e.p >= p_.umbralAlto && fotos_ < p_.maxFotos &&
        e.t - tFoto_ >= p_.entreFotosMs) {
      fotos_++;
      tFoto_ = e.t;
      a |= FOTO;
    }
    if (e.t - tPersona_ >= p_.finMs) {
      ventana_ = 0;
      a |= cerrar();
    }
    return a;
  }

  bool activo() const { return activo_; }
  uint32_t evento() const { return evento_; }
  int fotos() const { return fotos_; }
  uint32_t tInicio() const { return tInicio_; }

 private:
  static int bits(uint32_t v) {
    int c = 0;
    for (; v; v &= v - 1) c++;
    return c;
  }
  uint8_t cerrar() {
    if (!activo_) return NADA;
    activo_ = false;
    return FIN;
  }
  Parametros p_;
  uint32_t ventana_ = 0;
  bool activo_ = false;
  uint32_t evento_ = 0;
  uint32_t tInicio_ = 0, tPersona_ = 0, tFoto_ = 0;
  int fotos_ = 0;
};

}  // namespace vigilancia
