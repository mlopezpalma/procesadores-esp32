// protocolo.h — temas MQTT y mensajes JSON de la cámara 76a.
// Los mismos nombres están en python/vigilancia/protocolo.py, en la
// web (web/vigilancia/vigilancia.js) y en la aplicación de escritorio;
// test_vigilancia.py comprueba que coinciden.
#pragma once
#include <stdint.h>
#include <stdio.h>

namespace vigilancia {

constexpr char RAIZ[] = "libro";       // libro/<id>/vigilancia/...
constexpr char SERVICIO[] = "vigilancia";
constexpr char T_DISPONIBLE[] = "/disponible";  // online|offline, ret.
constexpr char T_ESTADO[] = "/estado";          // JSON, retenido
constexpr char T_EVENTO[] = "/evento";          // JSON, QoS 1
constexpr char T_FOTO[] = "/foto";              // JPEG, QoS 1, no ret.
constexpr char T_ORDEN[] = "/orden";            // armar|desarmar|foto

// {"evento":7,"tipo":"inicio","t":1764770000,"p":0.87,"fotos":1,
//  "dur_s":0}; t en segundos UTC (0 si aún no hay hora de NTP).
inline int jsonEvento(char* b, size_t n, uint32_t evento,
                      const char* tipo, uint32_t t, float p,
                      int fotos, uint32_t durS) {
  return snprintf(b, n,
                  "{\"evento\":%lu,\"tipo\":\"%s\",\"t\":%lu,"
                  "\"p\":%.2f,\"fotos\":%d,\"dur_s\":%lu}",
                  (unsigned long)evento, tipo, (unsigned long)t, p,
                  fotos, (unsigned long)durS);
}

inline int jsonEstado(char* b, size_t n, bool armada, bool privada,
                      bool persona, uint32_t eventos, float sdLibreMb,
                      uint32_t msInferencia) {
  return snprintf(b, n,
                  "{\"armada\":%s,\"privada\":%s,\"persona\":%s,"
                  "\"eventos\":%lu,\"sd_libre_mb\":%.0f,"
                  "\"ms_inferencia\":%lu}",
                  armada ? "true" : "false",
                  privada ? "true" : "false",
                  persona ? "true" : "false", (unsigned long)eventos,
                  sdLibreMb, (unsigned long)msInferencia);
}

}  // namespace vigilancia
