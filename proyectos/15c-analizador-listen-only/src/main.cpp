// 15c: analizador CAN en modo de solo escucha. No envía nada, ni
// siquiera el ACK: se puede colgar de un bus en marcha sin alterarlo.
// Imprime cada trama con el formato de candump (Linux, can-utils)
// y, cada 5 s, las tramas por segundo y la carga del bus.
#include <Arduino.h>
#include "bus_can.h"

constexpr uint32_t INFORME_MS = 5000;
uint64_t bitsVistos = 0;  // bits de trama estimados, sin relleno
uint32_t tramas = 0, tInforme = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  twai_filter_config_t todo = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  if (!arrancarCan(TWAI_MODE_LISTEN_ONLY, todo)) {
    Serial.println("No arranca el TWAI");
    while (true) delay(1000);
  }
  Serial.printf("Escuchando a %lu bit/s en RX=GPIO%d\n",
                (unsigned long)BITRATE, PIN_RX);
}

void loop() {
  twai_message_t m;
  while (twai_receive(&m, pdMS_TO_TICKS(10)) == ESP_OK) {
    double t = esp_timer_get_time() / 1e6;
    if (m.extd)
      Serial.printf("(%.6f) can0 %08lX#", t,
                    (unsigned long)m.identifier);
    else
      Serial.printf("(%.6f) can0 %03lX#", t,
                    (unsigned long)m.identifier);
    if (m.rtr) Serial.print("R");
    for (int k = 0; k < m.data_length_code && !m.rtr; k++)
      Serial.printf("%02X", m.data[k]);
    Serial.println();
    // 47 bits fijos (67 con 29 bits de identificador) + 8 por byte,
    // más 3 de espacio entre tramas; el relleno no se cuenta
    int n = m.rtr ? 0 : m.data_length_code;
    bitsVistos += (m.extd ? 67 : 47) + 8 * n;
    tramas++;
  }
  if (millis() - tInforme >= INFORME_MS) {
    float seg = (millis() - tInforme) / 1000.0f;
    tInforme = millis();
    float carga = 100.0f * bitsVistos / (BITRATE * seg);
    Serial.printf("# %.1f tramas/s, carga del bus >= %.1f %%\n",
                  tramas / seg, carga);
    bitsVistos = 0;
    tramas = 0;
  }
}
