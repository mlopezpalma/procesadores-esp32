// Máquina de estados del robot autónomo (capítulo 75). Recibe lo que
// saben los sensores y el mando y devuelve el estado y la orden (v, w)
// para la tarea de control. Prioridades: fallo, orden del usuario,
// persona, obstáculo, línea. w > 0 gira a la izquierda; el error de la
// línea e va de -1 a 1 y es positivo con la línea a la izquierda.
// C++ sin Arduino: las pruebas lo compilan con g++ y lo comparan con
// python/robot/comportamiento.py, que es la misma lógica.
#pragma once
#include <math.h>
#include <stdint.h>

namespace robot {

enum Estado : uint8_t {
  ESPERA, MANUAL, SIGUE_LINEA, BUSCA_LINEA, OBSTACULO, PERSONA, FALLO
};
enum Orden : uint8_t {
  NINGUNA, PARAR, ORDEN_MANUAL, ORDEN_AUTO, REARMAR
};
enum Motivo : uint8_t {
  SIN_FALLO, VUELCO, BATERIA, TOF_MUDO, CAMARA_MUDA, RADAR_MUDO
};

struct Parametros {         // hipótesis del libro; se ajustan en placa
  float vCrucero = 0.25f;   // m/s
  float kp = 3.0f;          // rad/s por unidad de error
  float kd = 0.15f;         // rad/s por (unidad de error)/s
  float dParada = 0.15f, dLento = 0.60f, dLibre = 0.30f;  // m
  float fMin = 0.2f;        // fracción mínima de vCrucero
  int32_t tLibre = 1000;    // ms libre antes de seguir
  float wBusqueda = 2.0f;   // rad/s
  int32_t tBusqueda = 4000, tPersona = 2000, tMando = 500;  // ms
  float dPersona = 1.0f;    // m
  int32_t tDatos = 300;     // ms: edad máxima de ToF, cámara, radar
  float inclinacionMax = 30.0f, vBateriaMin = 10.5f;  // grados, V
};

struct Entradas {
  int32_t t = 0;                    // ms desde el arranque
  Orden orden = NINGUNA;
  float vMando = 0, wMando = 0;     // última orden del mando
  int32_t tMando = 0;
  bool lineaVista = false;
  float eLinea = 0;                 // error de la línea
  int32_t tLinea = 0;               // ms del fotograma
  float dObst = INFINITY;           // m (ToF)
  int32_t tObst = 0;
  float dPersona = INFINITY;        // m (radar)
  int32_t tPersona = 0;             // ms de la última trama del radar
  float inclinacion = 0, vBateria = 12;  // grados, V
};

struct Salida {
  Estado estado;
  float v, w;
  Motivo motivo;
};

// 0 hasta dParada; de fMin a 1 hasta dLento; 1 más allá. Sin fMin el
// robot se acercaría cada vez más despacio y no llegaría a dParada.
inline float factorDistancia(float d, const Parametros& p) {
  if (d <= p.dParada) return 0;
  const float f = (d - p.dParada) / (p.dLento - p.dParada);
  return f > 1 ? 1 : (f < p.fMin ? p.fMin : f);
}

class Comportamiento {
 public:
  Parametros p;
  Estado estado = ESPERA;
  Motivo motivo = SIN_FALLO;

  bool automatico() const {
    return estado == SIGUE_LINEA || estado == BUSCA_LINEA ||
           estado == OBSTACULO || estado == PERSONA;
  }

  Salida paso(const Entradas& e) {
    const int32_t t = e.t;
    // 1. Fallos: mandan sobre todo lo demás
    Motivo m = SIN_FALLO;
    if (fabsf(e.inclinacion) > p.inclinacionMax) m = VUELCO;
    else if (e.vBateria < p.vBateriaMin) m = BATERIA;
    else if (automatico() && t - e.tObst > p.tDatos) m = TOF_MUDO;
    else if (automatico() && t - e.tLinea > p.tDatos) m = CAMARA_MUDA;
    else if (automatico() && t - e.tPersona > p.tDatos) m = RADAR_MUDO;
    if (m != SIN_FALLO) {
      motivo = m;
      ir(FALLO, t);
      return {FALLO, 0, 0, m};
    }
    if (estado == FALLO) {
      if (e.orden != REARMAR) return {FALLO, 0, 0, motivo};
      motivo = SIN_FALLO;
      ir(ESPERA, t);
    }
    // 2. Órdenes del usuario
    if (e.orden == PARAR) ir(ESPERA, t);
    else if (e.orden == ORDEN_MANUAL) ir(MANUAL, t);
    else if (e.orden == ORDEN_AUTO &&
             (estado == ESPERA || estado == MANUAL))
      ir(BUSCA_LINEA, t);
    // 3. Derivada del error con cada fotograma nuevo
    if (e.lineaVista && e.tLinea != tLineaPrev_) {
      if (tLineaPrev_ >= 0 && e.tLinea > tLineaPrev_)
        deriv_ = (e.eLinea - ePrev_) /
                 ((e.tLinea - tLineaPrev_) / 1000.0f);
      ePrev_ = e.eLinea;
      tLineaPrev_ = e.tLinea;
      sentido_ = e.eLinea >= 0 ? 1.0f : -1.0f;
    }
    // 4. Persona y obstáculo en los estados automáticos
    if (automatico()) {
      if (e.dPersona < p.dPersona) {
        tUltPersona_ = t;
        ir(PERSONA, t);
      } else if (estado == SIGUE_LINEA && e.dObst < p.dParada) {
        tLibre_ = t;
        ir(OBSTACULO, t);
      }
    }
    float v = 0, w = 0;
    if (estado == MANUAL) {
      if (t - e.tMando <= p.tMando) {
        v = e.vMando;
        w = e.wMando;
        if (v > 0) v *= factorDistancia(e.dObst, p);  // el ToF frena
      }
    } else if (estado == PERSONA) {
      if (t - tUltPersona_ >= p.tPersona) ir(BUSCA_LINEA, t);
    } else if (estado == OBSTACULO) {
      if (e.dObst < p.dLibre) tLibre_ = t;
      else if (t - tLibre_ >= p.tLibre) ir(BUSCA_LINEA, t);
    }
    if (estado == BUSCA_LINEA) {
      if (e.lineaVista) ir(SIGUE_LINEA, t);
      else if (t - tEstado_ >= p.tBusqueda) ir(ESPERA, t);
      else w = sentido_ * p.wBusqueda;
    }
    if (estado == SIGUE_LINEA) {
      if (!e.lineaVista) {
        ir(BUSCA_LINEA, t);
        w = sentido_ * p.wBusqueda;
      } else {
        v = p.vCrucero * factorDistancia(e.dObst, p) *
            (1.0f - 0.5f * fabsf(e.eLinea));
        w = p.kp * e.eLinea + p.kd * deriv_;
      }
    }
    return {estado, v, w, SIN_FALLO};
  }

 private:
  float sentido_ = 1, ePrev_ = 0, deriv_ = 0;
  int32_t tEstado_ = 0, tLibre_ = 0, tUltPersona_ = 0, tLineaPrev_ = -1;

  void ir(Estado nuevo, int32_t t) {
    if (nuevo != estado) {
      estado = nuevo;
      tEstado_ = t;
    }
  }
};

}  // namespace robot
