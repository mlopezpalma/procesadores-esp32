// Capítulo 25 — Puente H discreto: cuatro señales de puerta con tiempo
// muerto para un excitador con entradas separadas (HIN/LIN por rama).
// PWM de 20 kHz: la rama A lleva el ciclo d y la B, 1 - d, las dos
// alineadas al empezar el periodo. El motor ve +V o 0 (tres niveles con
// el signo) y su media es (2d - 1)·V. Órdenes por el monitor serie:
//   número de -100 a 100  tensión media en % de V (0 = parado)
//   f   freno: los dos lados bajos encendidos
//   l   rueda libre: el excitador deshabilitado (pin EN a 0)
// Prueba primero SIN potencia: mira las cuatro salidas en el
// osciloscopio. API de ESP-IDF 5.x; sin MCPWM en S2 ni C3.
#include <Arduino.h>
#include <driver/mcpwm_prelude.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_HIN_A = 18, PIN_LIN_A = 19;  // rama A
constexpr int PIN_HIN_B = 21, PIN_LIN_B = 22;  // rama B
constexpr int PIN_EN = 23;                     // habilita el excitador
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_HIN_A = 10, PIN_LIN_A = 11;
constexpr int PIN_HIN_B = 12, PIN_LIN_B = 22;
constexpr int PIN_EN = 23;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_HIN_A = 18, PIN_LIN_A = 19;
constexpr int PIN_HIN_B = 20, PIN_LIN_B = 21;
constexpr int PIN_EN = 22;
#else  // ESP32-S3
constexpr int PIN_HIN_A = 4, PIN_LIN_A = 5;
constexpr int PIN_HIN_B = 6, PIN_LIN_B = 7;
constexpr int PIN_EN = 15;
#endif

constexpr uint32_t RESOLUCION_HZ = 8000000;  // 1 tick = 125 ns
constexpr uint32_t PERIODO_TICKS = 400;      // 20 kHz
constexpr uint32_t TIEMPO_MUERTO_TICKS = 8;  // 1 us

struct Rama {
  mcpwm_cmpr_handle_t cmp;
  mcpwm_gen_handle_t alto, bajo;
};
Rama ramaA, ramaB;

// Crea una rama: operador, comparador y dos generadores. El bajo es la
// onda del alto invertida, con su subida retrasada (como en 05c).
Rama crearRama(mcpwm_timer_handle_t tmp, int pinAlto, int pinBajo) {
  Rama r;
  mcpwm_oper_handle_t op;
  mcpwm_operator_config_t co = {};
  co.group_id = 0;
  ESP_ERROR_CHECK(mcpwm_new_operator(&co, &op));
  ESP_ERROR_CHECK(mcpwm_operator_connect_timer(op, tmp));
  mcpwm_comparator_config_t cc = {};
  cc.flags.update_cmp_on_tez = true;
  ESP_ERROR_CHECK(mcpwm_new_comparator(op, &cc, &r.cmp));
  mcpwm_generator_config_t cg = {};
  cg.gen_gpio_num = pinAlto;
  ESP_ERROR_CHECK(mcpwm_new_generator(op, &cg, &r.alto));
  cg.gen_gpio_num = pinBajo;
  ESP_ERROR_CHECK(mcpwm_new_generator(op, &cg, &r.bajo));
  ESP_ERROR_CHECK(mcpwm_generator_set_action_on_timer_event(r.alto,
      MCPWM_GEN_TIMER_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP,
          MCPWM_TIMER_EVENT_EMPTY, MCPWM_GEN_ACTION_HIGH)));
  ESP_ERROR_CHECK(mcpwm_generator_set_action_on_compare_event(r.alto,
      MCPWM_GEN_COMPARE_EVENT_ACTION(MCPWM_TIMER_DIRECTION_UP, r.cmp,
          MCPWM_GEN_ACTION_LOW)));
  mcpwm_dead_time_config_t tm = {};
  tm.posedge_delay_ticks = TIEMPO_MUERTO_TICKS;
  ESP_ERROR_CHECK(mcpwm_generator_set_dead_time(r.alto, r.alto, &tm));
  tm = {};
  tm.negedge_delay_ticks = TIEMPO_MUERTO_TICKS;
  tm.flags.invert_output = true;
  ESP_ERROR_CHECK(mcpwm_generator_set_dead_time(r.alto, r.bajo, &tm));
  return r;
}

// Ciclo de una rama, de 0 a PERIODO_TICKS. En los extremos se fuerza
// la onda base (antes del tiempo muerto): 0 -> bajo encendido.
void cicloRama(Rama &r, uint32_t umbral) {
  if (umbral == 0) {
    mcpwm_generator_set_force_level(r.alto, 0, true);
  } else if (umbral >= PERIODO_TICKS) {
    mcpwm_generator_set_force_level(r.alto, 1, true);
  } else {
    mcpwm_comparator_set_compare_value(r.cmp, umbral);
    mcpwm_generator_set_force_level(r.alto, -1, true);
  }
}

// Tensión media pedida, de -1 a 1: d = (1 + m)/2 en A y 1 - d en B.
void fijarTension(float m) {
  m = constrain(m, -1.0f, 1.0f);
  const uint32_t umbralA = lroundf((1.0f + m) / 2 * PERIODO_TICKS);
  digitalWrite(PIN_EN, HIGH);
  cicloRama(ramaA, umbralA);
  cicloRama(ramaB, PERIODO_TICKS - umbralA);
  Serial.printf("media %+5.1f %%: A %lu y B %lu de %lu ticks\n",
                m * 100, (unsigned long)umbralA,
                (unsigned long)(PERIODO_TICKS - umbralA),
                (unsigned long)PERIODO_TICKS);
}

void frenar() {  // onda base a 0 en las dos ramas: bajos encendidos
  digitalWrite(PIN_EN, HIGH);
  mcpwm_generator_set_force_level(ramaA.alto, 0, true);
  mcpwm_generator_set_force_level(ramaB.alto, 0, true);
  Serial.println("freno: lados bajos encendidos");
}

void ruedaLibre() {  // el excitador apaga los cuatro transistores
  digitalWrite(PIN_EN, LOW);
  Serial.println("rueda libre: EN = 0");
}

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(20);
  pinMode(PIN_EN, OUTPUT);
  digitalWrite(PIN_EN, LOW);  // nada conduce hasta estar configurado
  delay(1500);
  mcpwm_timer_handle_t tmp;
  mcpwm_timer_config_t ct = {};
  ct.group_id = 0;
  ct.clk_src = MCPWM_TIMER_CLK_SRC_DEFAULT;
  ct.resolution_hz = RESOLUCION_HZ;
  ct.count_mode = MCPWM_TIMER_COUNT_MODE_UP;
  ct.period_ticks = PERIODO_TICKS;
  ESP_ERROR_CHECK(mcpwm_new_timer(&ct, &tmp));
  // Las dos ramas cuelgan del mismo temporizador: van en fase.
  ramaA = crearRama(tmp, PIN_HIN_A, PIN_LIN_A);
  ramaB = crearRama(tmp, PIN_HIN_B, PIN_LIN_B);
  cicloRama(ramaA, 0);  // onda base a 0 (EN sigue a 0)
  cicloRama(ramaB, 0);
  ESP_ERROR_CHECK(mcpwm_timer_enable(tmp));
  ESP_ERROR_CHECK(
      mcpwm_timer_start_stop(tmp, MCPWM_TIMER_START_NO_STOP));
  Serial.println("Ordenes: -100..100, f, l");
}

void loop() {
  if (!Serial.available()) return;
  String s = Serial.readStringUntil('\n');
  s.trim();
  if (s == "f") frenar();
  else if (s == "l") ruedaLibre();
  else if (s.length()) fijarTension(s.toFloat() / 100.0f);
}
