// Capítulo 74 — Sensor de habitación 74a: dispositivo final Zigbee
// dormido con dos endpoints. El 10 informa de temperatura y humedad
// (AHT20) y de la batería; el 11 es una zona IAS de contacto para la
// ventana. Despierta cada 5 min o al abrir o cerrar la ventana.
// Es el 47a del capítulo de Zigbee con la ventana y la batería.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ED
#error "Compila con -DZIGBEE_MODE_ED y la partición zigbee.csv"
#endif
#include <Adafruit_AHTX0.h>
#include <Preferences.h>
#include <Wire.h>

#include "Zigbee.h"
#include "config.h"
#include "despertar.h"
#include "pines.h"

ZigbeeTempSensor clima(EP_CLIMA);
ZigbeeContactSwitch ventana(EP_VENTANA);
Adafruit_AHTX0 aht;
volatile uint8_t pendientes = 0;   // informes sin confirmar

void alResponder(zb_cmd_type_t orden, esp_zb_zcl_status_t estado,
                 uint8_t ep, uint16_t cluster) {
  if (orden == ZB_CMD_REPORT_ATTRIBUTE && ep == EP_CLIMA &&
      estado == ESP_ZB_ZCL_STATUS_SUCCESS && pendientes)
    pendientes--;
}

static uint8_t bateria(float& v) {   // % por una recta: aproximado
  v = analogReadMilliVolts(PIN_VBAT) / 1000.0f * DIVISOR_VBAT;
  const float f = (v - VBAT_VACIA) / (VBAT_LLENA - VBAT_VACIA);
  return (uint8_t)constrain(f * 100, 0, 100);
}

static void inscribirVentana() {   // zona IAS: como el 47d
  Preferences p;
  p.begin("libro73a", false);
  if (p.getBool("inscrita", false)) {
    ventana.restoreIASZoneEnroll();
  } else {
    ventana.requestIASZoneEnroll();
    const uint32_t t0 = millis();
    while (!ventana.enrolled() && millis() - t0 < ESPERA_RED_MS)
      delay(50);
    if (ventana.enrolled()) p.putBool("inscrita", true);
  }
  p.end();
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_CONTACTO, INPUT);       // pull-up externa de 1 MΩ
  pinMode(PIN_BOTON, INPUT_PULLUP);
  if (porVentana()) delay(ANTIRREBOTE_MS);
  Wire.begin(PIN_SDA, PIN_SCL);
  const bool hayAht = aht.begin(&Wire);

  clima.setManufacturerAndModel("LibroESP32", "LibroSensor73a");
  clima.setMinMaxValue(-40, 85);      // rango del AHT20
  clima.setTolerance(0.3);
  clima.addHumiditySensor(0, 100, 2);
  clima.setPowerSource(ZB_POWER_SOURCE_BATTERY, 100, 37);
  Zigbee.onGlobalDefaultResponse(alResponder);
  Zigbee.addEndpoint(&clima);
  Zigbee.addEndpoint(&ventana);

  esp_zb_cfg_t cfg = ZIGBEE_DEFAULT_ED_CONFIG();
  cfg.nwk_cfg.zed_cfg.keep_alive = 10000;
  Zigbee.setTimeout(ESPERA_RED_MS);
  if (!Zigbee.begin(&cfg, false)) dormir();
  if (digitalRead(PIN_BOTON) == LOW) Zigbee.factoryReset();
  const uint32_t t0 = millis();
  while (!Zigbee.connected()) {
    if (millis() - t0 > ESPERA_RED_MS) dormir();
    delay(20);
  }
  inscribirVentana();

  // La ventana primero: es el aviso que corre prisa
  const bool abierta = digitalRead(PIN_CONTACTO) == HIGH;
  abierta ? ventana.setOpen() : ventana.setClosed();

  float t = temperatureRead(), hr = 0, v;
  if (hayAht) {
    sensors_event_t eh, et;
    aht.getEvent(&eh, &et);
    t = et.temperature;
    hr = eh.relative_humidity;
  }
  const uint8_t pct = bateria(v);
  clima.setTemperature(t);
  clima.setHumidity(hr);
  clima.setBatteryVoltage((uint8_t)(v * 10));   // en 100 mV
  clima.setBatteryPercentage(pct);
  pendientes = 2;
  clima.report();                     // temperatura y humedad
  clima.reportBatteryPercentage();
  const uint32_t t1 = millis();
  while (pendientes && millis() - t1 < ESPERA_ACK_MS) delay(10);
  Serial.printf("T %.2f HR %.1f bat %u %% ventana %s %s\n", t, hr, pct,
                abierta ? "abierta" : "cerrada",
                pendientes ? "sin confirmar" : "confirmado");
  dormir();
}

void loop() {}
