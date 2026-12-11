// Capítulo 9, proyecto g — El coprocesador ULP-FSM trabaja mientras
// la CPU principal duerme. Cada 100 ms el ULP suma 1 a un contador en
// la memoria RTC lenta; al llegar a 50 despierta a la CPU, que lo
// imprime, lo pone a cero y vuelve a dormir. El programa del ULP se
// escribe con las macros de ulp.h (ESP32, S2 y S3).
#include <Arduino.h>
#include <esp_sleep.h>
#include "ulp.h"
#include "soc/soc.h"

constexpr uint32_t PERIODO_ULP_US = 100000;  // 100 ms entre arranques
constexpr uint16_t UMBRAL = 50;              // despierta cada 50
constexpr uint32_t CONTADOR = 64;  // palabra de RTC_SLOW_MEM para el
                                   // dato, detrás del programa

RTC_DATA_ATTR uint32_t ciclos = 0;  // despertares de la CPU principal

static void cargarUlp() {
  const ulp_insn_t programa[] = {
      I_MOVI(R1, CONTADOR),  // R1 = dirección del contador (palabras)
      I_LD(R0, R1, 0),       // R0 = contador
      I_ADDI(R0, R0, 1),     // R0 = R0 + 1
      I_ST(R0, R1, 0),       // contador = R0
      I_BL(2, UMBRAL),       // si R0 < UMBRAL, salta 2: al HALT
      I_WAKE(),              // si no, despierta a la CPU principal
      I_HALT(),              // duerme hasta el próximo periodo
  };
  size_t n = sizeof programa / sizeof(ulp_insn_t);
  ulp_process_macros_and_load(0, programa, &n);
  ulp_set_wakeup_period(0, PERIODO_ULP_US);
}

void setup() {
  Serial.begin(115200);
  delay(500);
  uint32_t* rtcLenta = (uint32_t*)SOC_RTC_DATA_LOW;  // RTC_SLOW_MEM
  if (esp_sleep_get_wakeup_cause() != ESP_SLEEP_WAKEUP_ULP) {
    Serial.println("\nArranque en frío: cargo el programa del ULP");
    cargarUlp();
  } else {
    ciclos++;
    // El ULP escribe 16 bits útiles en la mitad baja de la palabra.
    Serial.printf("Despertar %lu por el ULP: contador = %lu\n",
                  (unsigned long)ciclos,
                  (unsigned long)(rtcLenta[CONTADOR] & 0xFFFF));
  }
  rtcLenta[CONTADOR] = 0;
  ulp_run(0);                       // el ULP empieza en la dirección 0
  esp_sleep_enable_ulp_wakeup();
  Serial.flush();
  esp_deep_sleep_start();
}

void loop() {}
