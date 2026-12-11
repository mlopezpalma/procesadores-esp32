// Ejercicio 36.11 — Dormir en light sleep y despertar con PENIRQ.
// PENIRQ solo avisa si la última orden al XPT2046 dejó PD = 00
// (leerTodo() termina así): con PD = 11 el conversor queda
// encendido y la resistencia que tira de PENIRQ, desconectada.
#include <Arduino.h>
#include <driver/gpio.h>
#include <esp_sleep.h>
#include "pines.h"
#include "xpt2046.h"

#if CONFIG_IDF_TARGET_ESP32
SPIClass busTactil(VSPI);
#else
SPIClass busTactil(HSPI);
#endif
Xpt2046 tactil(busTactil, T_CS, T_SPI_HZ);

void setup() {
  Serial.begin(115200);
  busTactil.begin(T_CLK, T_DO, T_DIN, T_CS);
  tactil.begin();
  tactil.leerTodo();                       // deja PD = 00
  pinMode(T_IRQ, INPUT);
  gpio_wakeup_enable((gpio_num_t)T_IRQ, GPIO_INTR_LOW_LEVEL);
  esp_sleep_enable_gpio_wakeup();
}

void loop() {
  Serial.println("a dormir hasta que toques");
  Serial.flush();
  esp_light_sleep_start();                 // la RAM se conserva
  const Xpt2046::Lectura l = tactil.leerTodo();
  Serial.printf("despierto: x %u y %u z1 %u\n", l.x, l.y, l.z1);
  while (digitalRead(T_IRQ) == LOW) {      // espera a que suelte
    tactil.leerTodo();
    delay(20);
  }
}
