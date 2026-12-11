// 15b: filtro de aceptación. El receptor solo deja pasar los
// identificadores estándar 0x120-0x127; el controlador descarta el
// resto sin molestar a la CPU. Escribe «e» en el monitor serie de
// una placa para que haga de emisora: recorre 0x100-0x13F.
#include <Arduino.h>
#include "bus_can.h"

constexpr uint32_t ID_BASE = 0x120;  // primer identificador aceptado
constexpr uint32_t ID_LIBRES = 0x7;  // bits que dan igual: 8 valores

// Filtro único, trama estándar: los bits 31-21 del código son el
// identificador, el 20 es RTR y los 19-0 miran los dos primeros
// bytes de datos. En la máscara, 1 = «da igual».
twai_filter_config_t filtroRango() {
  twai_filter_config_t f = {};
  f.acceptance_code = ID_BASE << 21;
  f.acceptance_mask = (ID_LIBRES << 21) | 0x1FFFFF;  // RTR y datos
  f.single_filter = true;
  return f;
}

bool emisor = false;
uint32_t id = 0x100, recibidas = 0, tEnvio = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  if (!arrancarCan(TWAI_MODE_NORMAL, filtroRango())) {
    Serial.println("No arranca el TWAI");
    while (true) delay(1000);
  }
  twai_filter_config_t f = filtroRango();
  Serial.printf("Filtro: código 0x%08lX máscara 0x%08lX\n",
                (unsigned long)f.acceptance_code,
                (unsigned long)f.acceptance_mask);
}

void loop() {
  if (Serial.available() && Serial.read() == 'e') {
    emisor = true;
    Serial.println("Modo emisor: 0x100..0x13F");
  }
  if (emisor && millis() - tEnvio >= 50) {
    tEnvio = millis();
    twai_message_t m = {};
    m.identifier = id;
    m.data_length_code = 1;
    m.data[0] = (uint8_t)id;
    twai_transmit(&m, 0);
    id = (id >= 0x13F) ? 0x100 : id + 1;
  }
  twai_message_t m;
  while (twai_receive(&m, 0) == ESP_OK) {
    recibidas++;
    Serial.printf("pasa 0x%03lX (%lu recibidas)\n",
                  (unsigned long)m.identifier,
                  (unsigned long)recibidas);
  }
}
