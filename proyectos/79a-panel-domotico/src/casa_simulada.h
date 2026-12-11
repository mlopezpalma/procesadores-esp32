// Casa simulada para probar el panel sin red: los aparatos
// confirman cada orden 300 ms después, como harían Zigbee2MQTT y
// el nodo 79b, y los sensores publican una medida por segundo
// (con el reloj acelerado ×60 de redHora). Solo la incluye red.cpp.
#pragma once
#include <math.h>

typedef void (*Encolar)(const char* tema, const char* carga);
static Encolar simEncolar;
static QueueHandle_t simOrdenes;
struct OrdenSim { char tema[64]; char carga[64]; };

static void tareaCasaSimulada(void*) {
  for (uint32_t k = 0;; k++) {
    OrdenSim o;
    // Espera una orden como mucho 1 s; si no hay, toca medir
    if (xQueueReceive(simOrdenes, &o, pdMS_TO_TICKS(1000))) {
      vTaskDelay(pdMS_TO_TICKS(300));    // lo que tarda el aparato
      char tema[64];
      strlcpy(tema, o.tema, sizeof tema);
      char* set = strstr(tema, "/set");
      if (!set) continue;
      *set = 0;
      if (o.carga[0] == '{') {           // luz Z2M: JSON tal cual
        simEncolar(tema, o.carga);
      } else {                           // relé: …/estado
        strlcat(tema, "/estado", sizeof tema);
        simEncolar(tema, o.carga);
      }
      continue;
    }
    const float h = (millis() / 1000.0f * 60 / 3600 + 8);  // horas
    char c[64];
    const float tInt = 21 + 1.5f * sinf((h - 9) * 0.2618f);
    const float tExt = 12 + 6 * sinf((h - 9) * 0.2618f);
    snprintf(c, sizeof c, "{\"temperature\":%.1f,\"humidity\":%d}",
             tInt, 48 + (int)(k % 5));
    simEncolar("zigbee2mqtt/salon/sensor", c);
    snprintf(c, sizeof c, "%.1f", tExt);
    simEncolar("casa/exterior/temperatura", c);
    snprintf(c, sizeof c, "%d", 300 + (int)(k * 37 % 900));
    simEncolar("casa/energia/potencia", c);
  }
}

static void casaSimuladaIniciar(Encolar encolar) {
  simEncolar = encolar;
  simOrdenes = xQueueCreate(8, sizeof(OrdenSim));
  xTaskCreatePinnedToCore(tareaCasaSimulada, "casa", 4096, nullptr,
                          1, nullptr, 0);
  // Estado inicial, como los mensajes retenidos de un broker
  encolar("zigbee2mqtt/salon/lampara",
          "{\"state\":\"OFF\",\"brightness\":180}");
  encolar("zigbee2mqtt/cocina/techo", "{\"state\":\"ON\"}");
  encolar("zigbee2mqtt/dormitorio/mesilla",
          "{\"state\":\"OFF\",\"brightness\":60}");
  encolar("casa/nodo-reles/disponible", "online");
  encolar("casa/nodo-reles/r1/estado", "OFF");
  encolar("casa/nodo-reles/r2/estado", "OFF");
}

static void casaSimuladaOrden(const char* tema, const char* carga) {
  OrdenSim o{};
  strlcpy(o.tema, tema, sizeof o.tema);
  strlcpy(o.carga, carga, sizeof o.carga);
  xQueueSend(simOrdenes, &o, 0);
}
