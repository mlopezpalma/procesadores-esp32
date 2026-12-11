// Capítulo 5 — MCPWM con salidas complementarias y tiempo muerto.
// Genera en PIN_ALTO y PIN_BAJO dos PWM de 20 kHz complementarios para
// los dos transistores de una rama de puente H. Entre que uno se apaga
// y el otro se enciende pasan TIEMPO_MUERTO_TICKS (1 us). Escribe un
// ciclo de trabajo (0-100) en el monitor serie para cambiarlo.
// Usa la API de ESP-IDF 5.x (driver/mcpwm_prelude.h). No hay MCPWM en
// el ESP32-S2 ni en el ESP32-C3.
#include <Arduino.h>
#include <driver/mcpwm_prelude.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_ALTO = 18;  // puerta del transistor del lado alto
constexpr int PIN_BAJO = 19;  // puerta del transistor del lado bajo
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_ALTO = 10;
constexpr int PIN_BAJO = 11;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_ALTO = 18;
constexpr int PIN_BAJO = 19;
#else  // ESP32-S3
constexpr int PIN_ALTO = 4;
constexpr int PIN_BAJO = 5;
#endif

// 8 MHz divide exacto a 160 MHz (ESP32, S3, C6) y a 96 MHz (H2).
constexpr uint32_t RESOLUCION_HZ = 8000000;   // 1 tick = 125 ns
constexpr uint32_t PERIODO_TICKS = 400;       // 8 MHz / 400 = 20 kHz
constexpr uint32_t TIEMPO_MUERTO_TICKS = 8;   // 8 x 125 ns = 1 us

mcpwm_cmpr_handle_t comparador = nullptr;

void configurarMcpwm() {
  mcpwm_timer_handle_t temporizador;
  mcpwm_timer_config_t ct = {};
  ct.group_id = 0;
  ct.clk_src = MCPWM_TIMER_CLK_SRC_DEFAULT;
  ct.resolution_hz = RESOLUCION_HZ;
  ct.count_mode = MCPWM_TIMER_COUNT_MODE_UP;
  ct.period_ticks = PERIODO_TICKS;
  ESP_ERROR_CHECK(mcpwm_new_timer(&ct, &temporizador));

  mcpwm_oper_handle_t operador;
  mcpwm_operator_config_t co = {};
  co.group_id = 0;  // el mismo grupo que el temporizador
  ESP_ERROR_CHECK(mcpwm_new_operator(&co, &operador));
  ESP_ERROR_CHECK(mcpwm_operator_connect_timer(operador, temporizador));

  mcpwm_comparator_config_t cc = {};
  cc.flags.update_cmp_on_tez = true;  // cambia el ciclo al pasar por 0
  ESP_ERROR_CHECK(mcpwm_new_comparator(operador, &cc, &comparador));

  mcpwm_gen_handle_t genAlto, genBajo;
  mcpwm_generator_config_t cg = {};
  cg.gen_gpio_num = PIN_ALTO;
  ESP_ERROR_CHECK(mcpwm_new_generator(operador, &cg, &genAlto));
  cg.gen_gpio_num = PIN_BAJO;
  ESP_ERROR_CHECK(mcpwm_new_generator(operador, &cg, &genBajo));

  // Forma de onda base: alto al empezar el periodo, bajo al comparar.
  ESP_ERROR_CHECK(mcpwm_generator_set_action_on_timer_event(genAlto,
      MCPWM_GEN_TIMER_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP,
          MCPWM_TIMER_EVENT_EMPTY, MCPWM_GEN_ACTION_HIGH)));
  ESP_ERROR_CHECK(mcpwm_generator_set_action_on_compare_event(genAlto,
      MCPWM_GEN_COMPARE_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP,
          comparador, MCPWM_GEN_ACTION_LOW)));

  // Tiempo muerto: el lado alto retrasa su subida; el bajo es la
  // misma onda invertida, con su subida (bajada de la base) retrasada.
  mcpwm_dead_time_config_t tm = {};
  tm.posedge_delay_ticks = TIEMPO_MUERTO_TICKS;
  ESP_ERROR_CHECK(mcpwm_generator_set_dead_time(genAlto, genAlto, &tm));
  tm = {};
  tm.negedge_delay_ticks = TIEMPO_MUERTO_TICKS;
  tm.flags.invert_output = true;
  ESP_ERROR_CHECK(mcpwm_generator_set_dead_time(genAlto, genBajo, &tm));

  ESP_ERROR_CHECK(mcpwm_timer_enable(temporizador));
  ESP_ERROR_CHECK(mcpwm_timer_start_stop(temporizador,
                                         MCPWM_TIMER_START_NO_STOP));
}

void fijarCiclo(uint32_t porCiento) {
  porCiento = min<uint32_t>(porCiento, 100);
  const uint32_t umbral = PERIODO_TICKS * porCiento / 100;
  mcpwm_comparator_set_compare_value(comparador, umbral);
  Serial.printf("Ciclo %lu %% -> comparador en %lu de %lu ticks\n",
                porCiento, umbral, PERIODO_TICKS);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  configurarMcpwm();
  fijarCiclo(50);
}

void loop() {
  if (Serial.available()) {
    fijarCiclo(Serial.parseInt());
    while (Serial.available()) Serial.read();
  }
}
