// Capítulo 5 — LEDC: resolución frente a frecuencia y brillo de un LED.
// 1) Para cada frecuencia de la tabla prueba ledcAttach() desde la
//    resolución más alta hacia abajo e imprime la primera que acepta.
// 2) Después sube y baja el brillo de un LED con corrección gamma.
#include <Arduino.h>
#include <esp_log.h>
#include <math.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_LED = 18;  // ánodo del LED, con 330 ohm en serie
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_LED = 18;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr uint8_t PIN_LED = 10;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr uint8_t PIN_LED = 4;
#endif

constexpr uint32_t FRECUENCIAS[] = {50,    1000,   5000,   20000,
                                    40000, 100000, 312500, 1000000};
constexpr uint8_t BITS_BRILLO = 12;      // 4096 niveles de brillo
constexpr uint32_t FREC_BRILLO = 5000;   // 5 kHz: sin parpadeo visible
constexpr float GAMMA = 2.2f;            // respuesta aproximada del ojo

uint8_t resolucionMaxima(uint32_t frecuencia) {
  for (uint8_t bits = SOC_LEDC_TIMER_BIT_WIDTH; bits >= 1; bits--) {
    if (ledcAttach(PIN_LED, frecuencia, bits)) {
      ledcDetach(PIN_LED);
      return bits;
    }
  }
  return 0;  // ninguna resolución sirve a esa frecuencia
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  esp_log_level_set("*", ESP_LOG_NONE);  // los fallos son esperados
  Serial.printf("Límite del chip: %d bits\n", SOC_LEDC_TIMER_BIT_WIDTH);
  Serial.println("frecuencia (Hz) -> bits maximos");
  for (uint32_t f : FRECUENCIAS) {
    Serial.printf("%9lu -> %u\n", f, resolucionMaxima(f));
  }
  esp_log_level_set("*", ESP_LOG_ERROR);
  if (!ledcAttach(PIN_LED, FREC_BRILLO, BITS_BRILLO)) {
    Serial.println("ledcAttach ha fallado");
  }
}

void loop() {
  const uint32_t maximo = (1u << BITS_BRILLO) - 1;
  for (int paso = 0; paso <= 200; paso++) {       // 0 % -> 100 % -> 0 %
    const float brillo = paso <= 100 ? paso / 100.0f
                                     : (200 - paso) / 100.0f;
    const uint32_t ciclo = lroundf(powf(brillo, GAMMA) * maximo);
    ledcWrite(PIN_LED, ciclo);
    delay(10);
  }
}
