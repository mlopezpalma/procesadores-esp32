// Capítulo 4 — Latencia de una interrupción GPIO.
// Un cable une PIN_SALIDA con PIN_ENTRADA. El programa sube la salida,
// la rutina de interrupción (ISR) de la entrada anota el contador de
// ciclos de la CPU y copia el flanco en PIN_ESPEJO (osciloscopio).
// Cada 1000 medidas imprime la latencia mínima, media y máxima.
#include <Arduino.h>
#include <esp_cpu.h>
#include <driver/gpio.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr gpio_num_t PIN_SALIDA = GPIO_NUM_18;   // provoca el flanco
constexpr gpio_num_t PIN_ENTRADA = GPIO_NUM_19;  // cable desde 18
constexpr gpio_num_t PIN_ESPEJO = GPIO_NUM_21;   // sonda 2 del osc.
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr gpio_num_t PIN_SALIDA = GPIO_NUM_18;
constexpr gpio_num_t PIN_ENTRADA = GPIO_NUM_19;
constexpr gpio_num_t PIN_ESPEJO = GPIO_NUM_20;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr gpio_num_t PIN_SALIDA = GPIO_NUM_10;
constexpr gpio_num_t PIN_ENTRADA = GPIO_NUM_11;
constexpr gpio_num_t PIN_ESPEJO = GPIO_NUM_12;
#else  // ESP32-S2, ESP32-S3 y ESP32-C3
constexpr gpio_num_t PIN_SALIDA = GPIO_NUM_4;
constexpr gpio_num_t PIN_ENTRADA = GPIO_NUM_5;
constexpr gpio_num_t PIN_ESPEJO = GPIO_NUM_6;
#endif

constexpr int MUESTRAS = 1000;            // medidas por informe
constexpr uint32_t ESPERA_MAX_US = 1000;  // sin cable: medida perdida

volatile uint32_t cicloEnIsr = 0;  // contador de ciclos al entrar
volatile bool hayFlanco = false;   // la ISR avisa al bucle

void ARDUINO_ISR_ATTR alSubir() {
  cicloEnIsr = esp_cpu_get_cycle_count();  // lo primero de todo
  gpio_set_level(PIN_ESPEJO, 1);
  hayFlanco = true;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_SALIDA, OUTPUT);
  pinMode(PIN_ESPEJO, OUTPUT);
  pinMode(PIN_ENTRADA, INPUT);
  gpio_set_level(PIN_SALIDA, 0);
  attachInterrupt(PIN_ENTRADA, alSubir, RISING);
  Serial.printf("CPU a %lu MHz. Une GPIO%d con GPIO%d.\n",
                getCpuFrequencyMhz(), PIN_SALIDA, PIN_ENTRADA);
}

void loop() {
  const uint32_t mhz = getCpuFrequencyMhz();
  const uint32_t limite = ESPERA_MAX_US * mhz;  // en ciclos
  uint32_t minimo = UINT32_MAX, maximo = 0, perdidas = 0;
  uint64_t suma = 0;
  for (int i = 0; i < MUESTRAS; i++) {
    hayFlanco = false;
    const uint32_t inicio = esp_cpu_get_cycle_count();
    gpio_set_level(PIN_SALIDA, 1);             // instante cero
    while (!hayFlanco &&
           esp_cpu_get_cycle_count() - inicio < limite) {
    }
    if (hayFlanco) {
      const uint32_t ciclos = cicloEnIsr - inicio;
      suma += ciclos;
      minimo = min(minimo, ciclos);
      maximo = max(maximo, ciclos);
    } else {
      perdidas++;
    }
    gpio_set_level(PIN_SALIDA, 0);
    gpio_set_level(PIN_ESPEJO, 0);
    delayMicroseconds(200);  // deja que la línea baje del todo
  }
  const uint32_t validas = MUESTRAS - perdidas;
  if (validas == 0) {
    Serial.println("Sin flancos: revisa el cable SALIDA-ENTRADA.");
  } else {
    Serial.printf("Latencia (us): min %.2f  media %.2f  max %.2f"
                  "  (%lu perdidas)\n",
                  minimo / (float)mhz,
                  suma / (float)validas / mhz,
                  maximo / (float)mhz, perdidas);
  }
  delay(2000);
}
