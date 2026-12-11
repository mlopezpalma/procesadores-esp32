// Capítulo 62 — Componente deficit_vapor: se suscribe a los dos
// sensores y, cuando cambia cualquiera, publica el DPV en kPa.
#include "deficit_vapor.h"
#include "calculo.h"
#include "esphome/core/log.h"

namespace esphome::deficit_vapor {

static const char *const TAG = "deficit_vapor";

void DeficitVapor::setup() {
  // Cada lectura nueva de una fuente despierta loop() una vez
  this->temp_->add_on_state_callback(
      [this](float) { this->enable_loop(); });
  this->hum_->add_on_state_callback(
      [this](float) { this->enable_loop(); });
  this->disable_loop();  // hasta que llegue la primera
}

void DeficitVapor::loop() {
  this->disable_loop();  // un cálculo por cada aviso
  if (!this->temp_->has_state() || !this->hum_->has_state())
    return;  // falta una de las dos
  const float t = this->temp_->state;
  const float hr = this->hum_->state;
  const float dpv = deficit_vapor_calculo::deficit_kpa(t, hr);
  if (std::isnan(dpv))
    ESP_LOGW(TAG, "Fuera de rango: T=%.1f °C, HR=%.1f %%", t, hr);
  else
    ESP_LOGD(TAG, "T=%.1f °C HR=%.1f %% -> DPV=%.2f kPa", t, hr, dpv);
  this->publish_state(dpv);
}

void DeficitVapor::dump_config() {
  LOG_SENSOR("", "Déficit de presión de vapor", this);
}

}  // namespace esphome::deficit_vapor
