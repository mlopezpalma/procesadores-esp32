// decision_nodo.h — qué envía el nodo en cada despertar (o nada).
// Sin Arduino: se prueba en el PC contra registrador/decision.py.
// Su estado cabe en la memoria RTC, que sobrevive al deep sleep.
//   - Un despertar es «anómalo» si al menos minFuera de sus ventanas
//     se salen (espectro o nivel, como en el capítulo 69).
//   - ANOMALIA tras «confirmar» despertares anómalos seguidos; si
//     sigue, se recuerda cada «recordar» despertares.
//   - NORMAL tras «salir» despertares normales seguidos.
//   - LATIDO si llevamos «latido» despertares sin enviar nada: así
//     la pasarela sabe que el nodo vive aunque no pase nada.
//   - Si un envío falla (sin ACK), se reintenta en los siguientes
//     despertares (maxReintentos intentos fallidos en total), salvo
//     que surja otro evento, que lo sustituye.
#pragma once
#include <stdint.h>
#include "evento.h"

namespace registrador {

struct Parametros {
  int minFuera = 2;          // de las ventanas de un despertar
  int confirmar = 2;
  int salir = 3;
  int recordar = 60;
  int latido = 60;
  int maxReintentos = 3;
};

struct Medida {              // resumen de un despertar
  int ventanas;
  int fueraEspectro;         // ventanas con error > umbral
  int fueraNivel;            // ventanas con rms > umbral
  float errorMax;
  float rmsMax;              // g
  uint16_t bateriaMv;
  uint16_t activoMs;
};

struct EstadoNodo {          // en RTC_DATA_ATTR en la placa
  uint32_t despertares = 0;
  uint32_t secuencia = 0;
  uint8_t anomalo = 0;
  uint16_t seguidas = 0;     // despertares del signo contrario
  uint16_t desdeEnvio = 0;
  uint16_t desdeAviso = 0;   // desde la última ANOMALIA
  uint8_t pendiente = 0;     // hay un evento sin confirmar
  uint8_t reintentos = 0;
  Evento ev = {};
};

// Decide; si hay que enviar, deja el evento en e.ev y devuelve true.
inline bool despertar(EstadoNodo& e, const Medida& m,
                      const Parametros& p = Parametros()) {
  e.despertares++;
  e.desdeEnvio++;
  e.desdeAviso++;
  const bool esp = m.fueraEspectro >= p.minFuera;
  const bool niv = m.fueraNivel >= p.minFuera;
  const bool fuera = esp || niv;
  int clase = -1;
  if (fuera != (e.anomalo != 0)) {
    e.seguidas++;
    if (fuera && e.seguidas >= p.confirmar) clase = ANOMALIA;
    if (!fuera && e.seguidas >= p.salir) clase = NORMAL;
  } else {
    e.seguidas = 0;
    if (e.anomalo && e.desdeAviso >= p.recordar) clase = ANOMALIA;
  }
  if (clase < 0 && e.desdeEnvio >= p.latido) clase = LATIDO;
  if (clase >= 0) {                     // evento nuevo
    if (clase != LATIDO) {
      e.anomalo = clase == ANOMALIA;
      e.seguidas = 0;
    }
    if (clase == ANOMALIA) e.desdeAviso = 0;
    Evento& v = e.ev;
    v.tipo = EVENTO_TIPO;
    v.version = EVENTO_VERSION;
    v.clase = uint8_t(clase);
    v.motivo = clase == ANOMALIA ? uint8_t((esp ? ESPECTRO : 0) |
                                           (niv ? NIVEL : 0))
                                 : 0;
    v.secuencia = ++e.secuencia;
    v.errorCent = uint16_t(m.errorMax * 100 > 65535 ? 65535
                                                    : m.errorMax * 100);
    v.rmsMg = uint16_t(m.rmsMax * 1000 > 65535 ? 65535
                                              : m.rmsMax * 1000);
    e.pendiente = 1;
    e.reintentos = 0;
  } else if (e.pendiente && e.reintentos >= p.maxReintentos) {
    e.pendiente = 0;                    // se da por perdido
  }
  if (!e.pendiente) return false;
  e.ev.despertares = e.despertares;
  e.ev.bateriaMv = m.bateriaMv;
  e.ev.activoMs = m.activoMs;
  return true;
}

// Resultado del envío: con ACK el evento queda entregado.
inline void confirmar(EstadoNodo& e, bool ack) {
  e.desdeEnvio = 0;
  if (ack)
    e.pendiente = 0;
  else
    e.reintentos++;
}

}  // namespace registrador
