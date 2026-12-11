// Puente H de dos entradas (DRV8833, TB6612 o L298N) con el MCPWM.
// IN1 e IN2 salen de dos generadores del mismo temporizador, cada uno
// con su comparador. Los cuatro estados del puente se obtienen así:
//   adelante: IN1 = PWM, IN2 = 0 (rápido) | IN1 = 1, IN2 = PWM' (lento)
//   atrás:    IN1 = 0, IN2 = PWM (rápido) | IN1 = PWM', IN2 = 1 (lento)
//   freno:    IN1 = IN2 = 1     rueda libre: IN1 = IN2 = 0
// PWM' es el PWM con ciclo 1 − d. Los niveles fijos se imponen con
// mcpwm_generator_set_force_level(); -1 devuelve el control al PWM.
// API de ESP-IDF 5.x (núcleo Arduino 3.x). Sin MCPWM en S2 ni C3.
#pragma once
#include <Arduino.h>
#include <driver/mcpwm_prelude.h>

class PuenteH {
 public:
  enum class Decaimiento { Lento, Rapido };

  // frecHz: frecuencia del PWM. Resolución fija de 8 MHz (125 ns),
  // divisor exacto de 160 MHz (ESP32, S3, C6) y de 96 MHz (H2).
  void iniciar(int pinIn1, int pinIn2, uint32_t frecHz = 20000,
               int grupo = 0) {
    periodo_ = RESOLUCION_HZ / frecHz;
    mcpwm_timer_config_t ct = {};
    ct.group_id = grupo;
    ct.clk_src = MCPWM_TIMER_CLK_SRC_DEFAULT;
    ct.resolution_hz = RESOLUCION_HZ;
    ct.count_mode = MCPWM_TIMER_COUNT_MODE_UP;
    ct.period_ticks = periodo_;
    ESP_ERROR_CHECK(mcpwm_new_timer(&ct, &temporizador_));

    mcpwm_operator_config_t co = {};
    co.group_id = grupo;
    ESP_ERROR_CHECK(mcpwm_new_operator(&co, &operador_));
    ESP_ERROR_CHECK(
        mcpwm_operator_connect_timer(operador_, temporizador_));

    mcpwm_comparator_config_t cc = {};
    cc.flags.update_cmp_on_tez = true;  // cambios al empezar periodo
    ESP_ERROR_CHECK(mcpwm_new_comparator(operador_, &cc, &cmpA_));
    ESP_ERROR_CHECK(mcpwm_new_comparator(operador_, &cc, &cmpB_));

    mcpwm_generator_config_t cg = {};
    cg.gen_gpio_num = pinIn1;
    ESP_ERROR_CHECK(mcpwm_new_generator(operador_, &cg, &genA_));
    cg.gen_gpio_num = pinIn2;
    ESP_ERROR_CHECK(mcpwm_new_generator(operador_, &cg, &genB_));
    accionesPwm(genA_, cmpA_);
    accionesPwm(genB_, cmpB_);

    ruedaLibre();  // arranca sin par
    ESP_ERROR_CHECK(mcpwm_timer_enable(temporizador_));
    ESP_ERROR_CHECK(mcpwm_timer_start_stop(temporizador_,
                                           MCPWM_TIMER_START_NO_STOP));
  }

  void decaimiento(Decaimiento d) { modo_ = d; }

  // ciclo entre -1 (atrás a tope) y +1 (adelante a tope).
  void fijar(float ciclo) {
    ciclo = constrain(ciclo, -1.0f, 1.0f);
    const float d = fabsf(ciclo);
    const bool adelante = ciclo >= 0;
    // El lado «activo» lleva el PWM y el otro, el nivel de reposo.
    mcpwm_gen_handle_t genPwm = adelante ? genA_ : genB_;
    mcpwm_gen_handle_t genFijo = adelante ? genB_ : genA_;
    mcpwm_cmpr_handle_t cmpPwm = adelante ? cmpA_ : cmpB_;
    if (modo_ == Decaimiento::Rapido) {
      fuerza(genFijo, 0);           // apagado: los dos a 0
      pwm(genPwm, cmpPwm, d);
    } else {
      // Lento: el lado fijo a 1 y el otro con ciclo 1 - d. Mientras
      // los dos están a 1 el motor queda en cortocircuito (freno).
      mcpwm_cmpr_handle_t cmpFijo = adelante ? cmpB_ : cmpA_;
      fuerza(genPwm, 1);
      pwm(genFijo, cmpFijo, 1.0f - d);
    }
  }

  void frenar() { fuerza(genA_, 1); fuerza(genB_, 1); }
  void ruedaLibre() { fuerza(genA_, 0); fuerza(genB_, 0); }
  uint32_t periodoTicks() const { return periodo_; }

 private:
  static constexpr uint32_t RESOLUCION_HZ = 8000000;
  mcpwm_timer_handle_t temporizador_ = nullptr;
  mcpwm_oper_handle_t operador_ = nullptr;
  mcpwm_cmpr_handle_t cmpA_ = nullptr, cmpB_ = nullptr;
  mcpwm_gen_handle_t genA_ = nullptr, genB_ = nullptr;
  uint32_t periodo_ = 400;
  Decaimiento modo_ = Decaimiento::Lento;

  // Onda base: 1 al empezar el periodo, 0 al llegar al comparador.
  static void accionesPwm(mcpwm_gen_handle_t g, mcpwm_cmpr_handle_t c) {
    ESP_ERROR_CHECK(mcpwm_generator_set_action_on_timer_event(g,
        MCPWM_GEN_TIMER_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP,
            MCPWM_TIMER_EVENT_EMPTY, MCPWM_GEN_ACTION_HIGH)));
    ESP_ERROR_CHECK(mcpwm_generator_set_action_on_compare_event(g,
        MCPWM_GEN_COMPARE_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP, c,
            MCPWM_GEN_ACTION_LOW)));
  }

  static void fuerza(mcpwm_gen_handle_t g, int nivel) {
    mcpwm_generator_set_force_level(g, nivel, true);
  }

  // Ciclo d en [0, 1]. En los extremos se fuerza el nivel: con el
  // comparador en 0 coincidirían «subir» y «bajar» en el mismo tick.
  void pwm(mcpwm_gen_handle_t g, mcpwm_cmpr_handle_t c, float d) {
    const uint32_t umbral = lroundf(d * periodo_);
    if (umbral == 0) {
      fuerza(g, 0);
    } else if (umbral >= periodo_) {
      fuerza(g, 1);
    } else {
      mcpwm_comparator_set_compare_value(c, umbral);
      mcpwm_generator_set_force_level(g, -1, true);  // vuelve al PWM
    }
  }
};
