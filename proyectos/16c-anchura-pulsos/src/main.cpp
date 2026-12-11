// Capítulo 16, proyecto c — Medir anchuras de pulso con el RMT.
// Usa directamente el driver de recepción de ESP-IDF 5.x
// (driver/rmt_rx.h). Un pin genera por software una ráfaga de 10
// pulsos de 100 µs con delayMicroseconds(); un cable la lleva al pin
// de recepción y el RMT mide cada nivel con ticks de 125 ns. Se ve
// cuánto se aparta un pulso hecho por software de lo pedido.
#include <Arduino.h>
#include <driver/rmt_rx.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_GEN = 4;       // genera la ráfaga (salida)
constexpr int PIN_RX = 18;       // la mide el RMT (cable desde 4)
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_GEN = 6;       // en el C6, 4 y 5 son de arranque
constexpr int PIN_RX = 7;
#else  // S2, S3, C3 y H2
constexpr int PIN_GEN = 4;
constexpr int PIN_RX = 5;
#endif
constexpr uint32_t F_RMT = 8000000;   // 8 MHz: 80/10 y 32/4 exactos
constexpr int PULSOS = 10;
constexpr uint32_t ANCHO_US = 100;    // anchura pedida a cada nivel

static rmt_channel_handle_t canal = nullptr;
static QueueHandle_t cola = nullptr;
static rmt_symbol_word_t simbolos[SOC_RMT_MEM_WORDS_PER_CHANNEL];

// Se llama desde la interrupción del RMT al terminar una recepción
static bool IRAM_ATTR alRecibir(rmt_channel_handle_t,
                                const rmt_rx_done_event_data_t *ev,
                                void *) {
  BaseType_t despierta = pdFALSE;
  xQueueSendFromISR(cola, ev, &despierta);
  return despierta == pdTRUE;
}

static void armarRecepcion() {
  rmt_receive_config_t rc = {};
  rc.signal_range_min_ns = 1000;     // pulsos < 1 µs: ruido
  rc.signal_range_max_ns = 2000000;  // 2 ms sin cambios: fin
  ESP_ERROR_CHECK(rmt_receive(canal, simbolos, sizeof(simbolos), &rc));
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  pinMode(PIN_GEN, OUTPUT);
  digitalWrite(PIN_GEN, LOW);
  rmt_rx_channel_config_t cfg = {};
  cfg.gpio_num = gpio_num_t(PIN_RX);
  cfg.clk_src = RMT_CLK_SRC_DEFAULT;
  cfg.resolution_hz = F_RMT;
  cfg.mem_block_symbols = SOC_RMT_MEM_WORDS_PER_CHANNEL;
  ESP_ERROR_CHECK(rmt_new_rx_channel(&cfg, &canal));
  cola = xQueueCreate(1, sizeof(rmt_rx_done_event_data_t));
  rmt_rx_event_callbacks_t cb = {};
  cb.on_recv_done = alRecibir;
  ESP_ERROR_CHECK(rmt_rx_register_event_callbacks(canal, &cb, nullptr));
  ESP_ERROR_CHECK(rmt_enable(canal));
  Serial.printf("RMT RX en GPIO%d, tick %.0f ns, %d símbolos\n", PIN_RX,
                1e9 / F_RMT, int(SOC_RMT_MEM_WORDS_PER_CHANNEL));
}

static float us(uint32_t ticks) { return ticks * 1e6f / F_RMT; }

void loop() {
  static bool armado = false;
  if (!armado) {         // rmt_receive() solo si no hay otra pendiente
    armarRecepcion();
    armado = true;
  }
  for (int k = 0; k < PULSOS; k++) {     // ráfaga por software
    digitalWrite(PIN_GEN, HIGH);
    delayMicroseconds(ANCHO_US);
    digitalWrite(PIN_GEN, LOW);
    delayMicroseconds(ANCHO_US);
  }
  rmt_rx_done_event_data_t ev;
  if (xQueueReceive(cola, &ev, pdMS_TO_TICKS(100)) != pdTRUE) {
    Serial.printf("Sin datos: ¿falta el cable GPIO%d-GPIO%d?\n",
                  PIN_GEN, PIN_RX);
    delay(1000);
    return;
  }
  armado = false;
  float minimo = 1e9f, maximo = 0, suma = 0;
  int n = 0;
  for (size_t i = 0; i < ev.num_symbols; i++) {
    const rmt_symbol_word_t &s = ev.received_symbols[i];
    // Solo los niveles altos completos: duration0 con level0 = 1
    if (s.level0 == 1 && s.duration0 > 0) {
      const float a = us(s.duration0);
      minimo = min(minimo, a);
      maximo = max(maximo, a);
      suma += a;
      n++;
    }
  }
  if (n > 0) {
    Serial.printf("%d pulsos altos: media %.3f us, min %.3f, max %.3f "
                  "(pedido %lu us)\n", n, suma / n, minimo, maximo,
                  (unsigned long)ANCHO_US);
  }
  delay(1000);
}
