// Capítulo 9, proyecto f — Light sleep: la RAM y el estado se
// conservan. Duerme 2 s por temporizador o hasta que el botón lleve
// el pin a nivel bajo, y mide lo que tarda en volver a ejecutar.
#include <Arduino.h>
#include <driver/gpio.h>
#include <esp_sleep.h>
#include <esp_timer.h>

constexpr uint64_t DORMIR_US = 2000000;  // 2 s
#if CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6 || \
    CONFIG_IDF_TARGET_ESP32H2
constexpr gpio_num_t BOTON = GPIO_NUM_9;  // botón BOOT de la placa
#else
constexpr gpio_num_t BOTON = GPIO_NUM_0;  // botón BOOT de la placa
#endif

uint32_t vueltas = 0;  // RAM normal: en light sleep no se pierde

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(BOTON, INPUT_PULLUP);
  gpio_wakeup_enable(BOTON, GPIO_INTR_LOW_LEVEL);
  esp_sleep_enable_gpio_wakeup();
  esp_sleep_enable_timer_wakeup(DORMIR_US);
  Serial.println("\nvuelta  causa     dormido(ms)  exceso(µs)");
}

void loop() {
  Serial.flush();
  int64_t t0 = esp_timer_get_time();  // esp_timer sigue contando
  esp_light_sleep_start();            // aquí se para la CPU
  int64_t t1 = esp_timer_get_time();  // ... y aquí sigue
  bool porBoton = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_GPIO;
  vueltas++;
  // Por temporizador, lo que pase de 2 s es el coste de despertar.
  Serial.printf("%6lu  %-8s %10.1f  %10lld\n", (unsigned long)vueltas,
                porBoton ? "botón" : "tiempo", (t1 - t0) / 1000.0,
                porBoton ? 0LL : (long long)(t1 - t0 - DORMIR_US));
  if (porBoton) {
    while (digitalRead(BOTON) == LOW) delay(10);  // espera a soltar
  }
}
