// Capítulo 62 — Componente propio de ESPHome: un sensor que
// calcula el déficit de presión de vapor a partir de otros dos.
#pragma once
#include "esphome/core/component.h"
#include "esphome/components/sensor/sensor.h"

namespace esphome::deficit_vapor {

class DeficitVapor : public Component, public sensor::Sensor {
 public:
  // La llama el código que genera sensor.py (to_code)
  void set_fuentes(sensor::Sensor *temp, sensor::Sensor *hum) {
    this->temp_ = temp;
    this->hum_ = hum;
  }
  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override {
    return setup_priority::DATA;  // después de sus fuentes
  }

 protected:
  sensor::Sensor *temp_{nullptr};
  sensor::Sensor *hum_{nullptr};
};

}  // namespace esphome::deficit_vapor
