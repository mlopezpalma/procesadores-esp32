// Capítulo 74 — Interruptor 74c. Duerme en deep sleep hasta que se
// pulsa; entonces se reengancha a su padre, manda Toggle a lo que
// tenga en su tabla de enlaces (la luz 74b, enlazada por Zigbee2MQTT)
// y vuelve a dormir. El enlace funciona aunque el servidor esté
// apagado. Al encenderlo, o con una pulsación de 3 s, se queda
// despierto 3 min para que Zigbee2MQTT lo entreviste y lo enlace.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ED
#error "Compila con -DZIGBEE_MODE_ED y la partición zigbee.csv"
#endif
#include <esp_sleep.h>

#include "Zigbee.h"
#include "config.h"
#include "pines.h"

ZigbeeSwitch interruptor(EP_INTERRUPTOR);
volatile bool contestada = false;

void alResponder(zb_cmd_type_t, esp_zb_zcl_status_t) {
  contestada = true;                 // la luz confirmó la orden
}

static bool pulsado() { return digitalRead(PIN_PULSADOR) == LOW; }

[[noreturn]] static void dormir() {
  while (pulsado()) delay(10);       // si no, EXT1 despierta ya
  esp_sleep_enable_ext1_wakeup_io(1ULL << PIN_PULSADOR,
                                  ESP_EXT1_WAKEUP_ANY_LOW);
  esp_sleep_enable_timer_wakeup(VIGILIA_S * 1000000ULL);
  Serial.printf("despierto %lu ms; a dormir\n", millis());
  Serial.flush();
  esp_deep_sleep_start();
}

static void conmutar() {
  const uint32_t t0 = millis();      // la tabla se lee al arrancar
  while (!interruptor.bound() && millis() - t0 < ESPERA_ENLACE_MS)
    delay(10);
  if (!interruptor.bound()) {
    Serial.println("Sin enlaces: enlázalo desde Zigbee2MQTT");
    return;
  }
  contestada = false;
  interruptor.lightToggle();         // a todos sus destinos
  const uint32_t t1 = millis();
  while (!contestada && millis() - t1 < ESPERA_LUZ_MS) delay(5);
  Serial.printf("Toggle %s en %lu ms\n",
                contestada ? "confirmado" : "sin respuesta",
                millis() - t1);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PULSADOR, INPUT);      // pull-up externa de 100 kΩ
  const auto causa = esp_sleep_get_wakeup_cause();
  const uint32_t t0 = millis();
  while (pulsado() && millis() - t0 < PULSACION_LARGA_MS) delay(10);
  const bool larga = millis() - t0 >= PULSACION_LARGA_MS;
  const bool enlace = larga || (causa != ESP_SLEEP_WAKEUP_EXT1 &&
                                causa != ESP_SLEEP_WAKEUP_TIMER);

  interruptor.setManufacturerAndModel("LibroESP32",
                                      "LibroInterruptor73c");
  interruptor.setPowerSource(ZB_POWER_SOURCE_BATTERY, 100, 30);
  interruptor.onDefaultResponse(alResponder);
  Zigbee.addEndpoint(&interruptor);
  esp_zb_cfg_t cfg = ZIGBEE_DEFAULT_ED_CONFIG();
  // El padre lo da por perdido tras ≈ 11 días sin noticias; despierta
  // una vez al día para que no ocurra (VIGILIA_S).
  cfg.nwk_cfg.zed_cfg.ed_timeout = ESP_ZB_ED_AGING_TIMEOUT_16384MIN;
  Zigbee.setTimeout(ESPERA_RED_MS);
  if (!Zigbee.begin(&cfg, false)) dormir();
  const uint32_t t1 = millis();
  while (!Zigbee.connected()) {
    if (millis() - t1 > ESPERA_RED_MS) dormir();
    delay(10);
  }
  Serial.printf("En la red en %lu ms\n", millis() - t1);
  if (causa == ESP_SLEEP_WAKEUP_EXT1 && !larga) conmutar();
  if (!enlace) dormir();
  Serial.printf("Modo enlace: %lu s despierto\n", MODO_ENLACE_S);
  const uint32_t t2 = millis();
  bool antes = pulsado();
  while (millis() - t2 < MODO_ENLACE_S * 1000) {   // atiende pulsos
    const bool ahora = pulsado();
    if (ahora && !antes) conmutar();
    antes = ahora;
    delay(20);
  }
  interruptor.printBoundDevices(Serial);
  dormir();
}

void loop() {}
