// Capítulo 9, proyecto e — Deep sleep con memoria RTC.
// Cuenta los despertares en una variable RTC_DATA_ATTR, dice por qué
// se despertó y vuelve a dormir 10 s o hasta que se pulse el botón.
// El método del botón depende de la variante (soc_caps.h, IDF 5.5.6).
#include <Arduino.h>
#include <esp_sleep.h>
#include <esp_timer.h>

constexpr uint64_t DORMIR_US = 10ULL * 1000000;  // 10 s
#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32S2 || \
    CONFIG_IDF_TARGET_ESP32S3
constexpr gpio_num_t BOTON = GPIO_NUM_0;  // botón BOOT, pin RTC
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr gpio_num_t BOTON = GPIO_NUM_4;  // C3: solo GPIO0–5 despiertan
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr gpio_num_t BOTON = GPIO_NUM_2;  // C6: GPIO0–7 (dominio LP)
#else
constexpr gpio_num_t BOTON = GPIO_NUM_NC;  // H2: solo temporizador
#endif

RTC_DATA_ATTR uint32_t despertares = 0;  // sobrevive al deep sleep
RTC_DATA_ATTR int64_t dormidoUs = 0;     // tiempo total dormido

static const char* causa() {
  switch (esp_sleep_get_wakeup_cause()) {
    case ESP_SLEEP_WAKEUP_TIMER: return "temporizador";
    case ESP_SLEEP_WAKEUP_EXT0: return "EXT0 (un pin RTC)";
    case ESP_SLEEP_WAKEUP_EXT1: return "EXT1 (varios pines)";
    case ESP_SLEEP_WAKEUP_GPIO: return "GPIO";
    case ESP_SLEEP_WAKEUP_ULP: return "ULP";
    default: return "encendido o RESET";
  }
}

static void prepararBoton() {
  if (BOTON == GPIO_NUM_NC || !esp_sleep_is_valid_wakeup_gpio(BOTON)) {
    Serial.println("Botón no disponible: solo temporizador.");
    return;
  }
#if SOC_PM_SUPPORT_EXT0_WAKEUP
  esp_sleep_enable_ext0_wakeup(BOTON, 0);  // despierta a nivel bajo
#elif SOC_GPIO_SUPPORT_DEEPSLEEP_WAKEUP
  esp_deep_sleep_enable_gpio_wakeup(1ULL << BOTON,
                                    ESP_GPIO_WAKEUP_GPIO_LOW);
#endif
}

void setup() {
  Serial.begin(115200);
  delay(500);
  despertares++;
  Serial.printf("\nDespertar %lu, causa: %s\n",
                (unsigned long)despertares, causa());
  Serial.printf("Dormido en total: %.1f s\n", dormidoUs / 1e6);
  Serial.print("Pines que pueden despertar: ");
  for (int g = 0; g < GPIO_NUM_MAX; g++) {
    if (esp_sleep_is_valid_wakeup_gpio(gpio_num_t(g))) {
      Serial.printf("%d ", g);
    }
  }
  Serial.println();
  esp_sleep_enable_timer_wakeup(DORMIR_US);
  prepararBoton();
  Serial.printf("Despierto %.0f ms. A dormir.\n",
                esp_timer_get_time() / 1000.0);
  Serial.flush();  // que salga todo antes de apagar la UART
  dormidoUs += DORMIR_US;
  esp_deep_sleep_start();  // no vuelve: el próximo despertar es un
}                          // arranque nuevo que entra por setup()

void loop() {}
