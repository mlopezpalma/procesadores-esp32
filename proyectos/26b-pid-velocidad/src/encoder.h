// Encoder incremental en cuadratura leído con el contador PCNT.
// Cuenta los cuatro flancos de A y B (x4): sube en un sentido y baja
// en el otro. El contador del chip es de 16 bits con signo; con
// accum_count y dos puntos de aviso en los límites, el controlador
// suma los desbordes y pcnt_unit_get_count() da la cuenta total.
// API de ESP-IDF 5.x (driver/pulse_cnt.h). Sin PCNT en el ESP32-C3.
#pragma once
#include <Arduino.h>
#include <driver/pulse_cnt.h>

class EncoderPcnt {
 public:
  // filtroNs: pulsos más cortos que esto se descartan (ruido).
  void iniciar(int pinA, int pinB, uint32_t filtroNs = 1000) {
    pcnt_unit_config_t cu = {};
    cu.low_limit = -LIMITE;
    cu.high_limit = LIMITE;
    cu.flags.accum_count = true;  // suma los desbordes
    ESP_ERROR_CHECK(pcnt_new_unit(&cu, &unidad_));

    pcnt_glitch_filter_config_t filtro = {};
    filtro.max_glitch_ns = filtroNs;
    ESP_ERROR_CHECK(pcnt_unit_set_glitch_filter(unidad_, &filtro));

    // Canal A: cuenta los flancos de A; el nivel de B da el sentido.
    pcnt_chan_config_t ca = {};
    ca.edge_gpio_num = pinA;
    ca.level_gpio_num = pinB;
    pcnt_channel_handle_t canalA, canalB;
    ESP_ERROR_CHECK(pcnt_new_channel(unidad_, &ca, &canalA));
    // Canal B: cuenta los flancos de B; el nivel de A da el sentido.
    pcnt_chan_config_t cb = {};
    cb.edge_gpio_num = pinB;
    cb.level_gpio_num = pinA;
    ESP_ERROR_CHECK(pcnt_new_channel(unidad_, &cb, &canalB));

    ESP_ERROR_CHECK(pcnt_channel_set_edge_action(canalA,
        PCNT_CHANNEL_EDGE_ACTION_DECREASE,    // subida de A
        PCNT_CHANNEL_EDGE_ACTION_INCREASE));  // bajada de A
    ESP_ERROR_CHECK(pcnt_channel_set_level_action(canalA,
        PCNT_CHANNEL_LEVEL_ACTION_KEEP,       // B alto: igual
        PCNT_CHANNEL_LEVEL_ACTION_INVERSE));  // B bajo: al revés
    ESP_ERROR_CHECK(pcnt_channel_set_edge_action(canalB,
        PCNT_CHANNEL_EDGE_ACTION_INCREASE,
        PCNT_CHANNEL_EDGE_ACTION_DECREASE));
    ESP_ERROR_CHECK(pcnt_channel_set_level_action(canalB,
        PCNT_CHANNEL_LEVEL_ACTION_KEEP,
        PCNT_CHANNEL_LEVEL_ACTION_INVERSE));

    // Los avisos en los límites hacen que el controlador acumule.
    ESP_ERROR_CHECK(pcnt_unit_add_watch_point(unidad_, LIMITE));
    ESP_ERROR_CHECK(pcnt_unit_add_watch_point(unidad_, -LIMITE));
    ESP_ERROR_CHECK(pcnt_unit_enable(unidad_));
    ESP_ERROR_CHECK(pcnt_unit_clear_count(unidad_));
    ESP_ERROR_CHECK(pcnt_unit_start(unidad_));
  }

  // Cuenta acumulada desde el arranque (positiva en un sentido).
  int cuentas() const {
    int valor = 0;
    pcnt_unit_get_count(unidad_, &valor);
    return valor;
  }

 private:
  static constexpr int LIMITE = 30000;  // < 32767 (16 bits con signo)
  pcnt_unit_handle_t unidad_ = nullptr;
};
