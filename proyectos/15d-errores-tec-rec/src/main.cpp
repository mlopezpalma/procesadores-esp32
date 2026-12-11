// 15d: errores del bus CAN. Envía una trama cada 100 ms y muestra
// las alertas del driver y los contadores de errores de transmisión
// (TEC) y de recepción (REC). Provoca los fallos así:
//   - desconecta la otra placa: nadie da el ACK;
//   - quita las dos resistencias de 120 ohmios;
//   - escribe «v» en una placa: cambia entre 500 y 250 kbit/s.
// Con «r» se pide la recuperación tras un bus-off.
#include <Arduino.h>
#include "bus_can.h"

constexpr uint32_t ALERTAS =
    TWAI_ALERT_TX_SUCCESS | TWAI_ALERT_TX_FAILED |
    TWAI_ALERT_BUS_ERROR | TWAI_ALERT_ERR_PASS | TWAI_ALERT_ERR_ACTIVE |
    TWAI_ALERT_BUS_OFF | TWAI_ALERT_BUS_RECOVERED |
    TWAI_ALERT_ABOVE_ERR_WARN;
bool lenta = false;  // true: 250 kbit/s (velocidad equivocada)
uint32_t tEnvio = 0, tEstado = 0;

void arrancar() {
  twai_filter_config_t todo = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  twai_general_config_t g = TWAI_GENERAL_CONFIG_DEFAULT(
      PIN_TX, PIN_RX, TWAI_MODE_NORMAL);
  g.alerts_enabled = ALERTAS;
  twai_timing_config_t t = temporizacion();
  if (lenta) t.quanta_resolution_hz /= 2;  // TQ y bit dobles
  twai_driver_install(&g, &t, &todo);
  twai_start();
  Serial.printf("%s kbit/s\n", lenta ? "250" : "500");
}

void setup() {
  Serial.begin(115200);
  delay(500);
  arrancar();
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'v') {  // otra velocidad: se reinstala el driver
      twai_stop();
      twai_driver_uninstall();
      lenta = !lenta;
      arrancar();
    } else if (c == 'r') {
      Serial.printf("recuperación: %s\n",
                    esp_err_to_name(twai_initiate_recovery()));
    }
  }
  if (millis() - tEnvio >= 100) {
    tEnvio = millis();
    twai_message_t m = {};
    m.identifier = 0x0A5;
    m.data_length_code = 2;
    m.data[0] = 0xCA;
    m.data[1] = 0xFE;
    twai_transmit(&m, 0);
  }
  uint32_t a;
  if (twai_read_alerts(&a, 0) == ESP_OK) {
    if (a & TWAI_ALERT_BUS_ERROR) Serial.println("! error de bus");
    if (a & TWAI_ALERT_ABOVE_ERR_WARN) Serial.println("! aviso: > 96");
    if (a & TWAI_ALERT_ERR_PASS) Serial.println("! error pasivo");
    if (a & TWAI_ALERT_ERR_ACTIVE) Serial.println("! error activo");
    if (a & TWAI_ALERT_BUS_OFF) Serial.println("! BUS-OFF ('r')");
    if (a & TWAI_ALERT_BUS_RECOVERED) {
      Serial.println("! recuperado");
      twai_start();  // tras recuperarse queda parado
    }
  }
  if (millis() - tEstado >= 1000) {
    tEstado = millis();
    twai_status_info_t s;
    twai_get_status_info(&s);
    const char* nombres[] = {"parado", "en marcha", "bus-off",
                             "recuperando"};
    Serial.printf("estado %s  TEC=%lu REC=%lu  errores de bus=%lu"
                  "  fallidas=%lu\n", nombres[s.state],
                  (unsigned long)s.tx_error_counter,
                  (unsigned long)s.rx_error_counter,
                  (unsigned long)s.bus_error_count,
                  (unsigned long)s.tx_failed_count);
  }
}
