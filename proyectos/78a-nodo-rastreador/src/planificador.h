// Planificación de envíos del rastreador (capítulo 78): decide en cada
// despertar si se envía y cuánto se duerme. Respeta el ciclo de
// trabajo del 1 % (silencio de 99 veces el tiempo en el aire) y la
// política de uso justo de TTN con un cubo de fichas: se rellena a
// 25 s de aire al día y guarda hasta 5 s, así que en 24 h no se pasa
// de 30 s. Todo en enteros, como python/rastreador/planificador.py.
#pragma once
#include <stdint.h>

namespace rastreo {

constexpr int64_t DIA = 86400;

struct Reglas {
  int32_t tMov = 60, tParado = 900, tDespertarParado = 300;  // s
  double dMov = 25.0;          // m desde el último envío: «se mueve»
  int32_t cicloInv = 100;      // 1/ciclo de trabajo (1 %)
  int64_t cuotaDiaMs = 25000, cuboMaxMs = 5000;
  int32_t tMin = 10;           // s mínimos de sueño
};

struct EstadoEnvio {           // vive en la memoria RTC
  int64_t t = 0;               // s desde el primer arranque
  int64_t tUltimoEnvio = -1000000000;
  int64_t tPermitido = 0;      // s: fin del silencio
  int64_t cubo = 5000 * DIA;   // en 1/86 400 ms; empieza lleno
  int64_t tCubo = 0;
};

enum Motivo {
  ESPERA, CICLO, CUOTA, ALARMA_ENV, MOVIMIENTO_ENV, LATIDO
};

struct Decision {
  bool enviar;
  int32_t dormir;              // s
  Motivo motivo;
};

inline int64_t techo(int64_t a, int64_t b) { return (a + b - 1) / b; }

inline Decision decidir(EstadoEnvio& e, const Reglas& r, int64_t toaMs,
                        double movidoM, bool alarma) {
  const int64_t lleno = r.cuboMaxMs * DIA;
  e.cubo += (e.t - e.tCubo) * r.cuotaDiaMs;
  if (e.cubo > lleno) e.cubo = lleno;
  e.tCubo = e.t;
  const bool mov = movidoM > r.dMov;
  const int32_t intervalo = mov ? r.tMov : r.tParado;
  const int32_t despertar = mov ? r.tMov : r.tDespertarParado;
  if (!alarma && e.t - e.tUltimoEnvio < intervalo)
    return {false, despertar, ESPERA};
  const int64_t coste = toaMs * DIA;
  if (e.t < e.tPermitido) {
    const int64_t s = e.tPermitido - e.t;
    return {false, int32_t(s > r.tMin ? s : r.tMin), CICLO};
  }
  if (e.cubo < coste) {
    const int64_t s = techo(coste - e.cubo, r.cuotaDiaMs);
    return {false, int32_t(s > r.tMin ? s : r.tMin), CUOTA};
  }
  e.cubo -= coste;
  e.tUltimoEnvio = e.t;
  e.tPermitido = e.t + techo(toaMs * (r.cicloInv - 1), 1000);
  return {true, despertar,
          alarma ? ALARMA_ENV : (mov ? MOVIMIENTO_ENV : LATIDO)};
}

}  // namespace rastreo
