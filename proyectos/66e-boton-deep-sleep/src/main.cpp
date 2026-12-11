// Capítulo 66, proyecto 66e: cámara de fotos con botón y deep sleep.
// La placa duerme hasta que pulsas el botón (despertar ext0 por nivel
// bajo), hace una foto XGA, la guarda en la microSD y vuelve a dormir.
#include <Arduino.h>
#include <Preferences.h>
#include "driver/gpio.h"
#include "driver/rtc_io.h"
#include "placa_camara.h"
#include "tarjeta_sd.h"

// Botón a GND con pull-up de 10 kΩ; debe ser un pin RTC.
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_BOTON = 13;   // libre con la SD en modo de 1 bit
#elif defined(PLACA_S3_EYE)
constexpr int PIN_BOTON = 0;    // el botón BOOT de la placa
#else
constexpr int PIN_BOTON = 2;    // D1 de la XIAO ESP32S3 Sense
#endif
constexpr bool USAR_FLASH = false;    // true: LED blanco en la foto
constexpr int DESCARTES = 4;

void dormir() {
  esp_camera_deinit();
  if (CAM_PWDN >= 0) {
    pinMode(CAM_PWDN, OUTPUT);
    digitalWrite(CAM_PWDN, HIGH);       // sensor en reposo
    gpio_hold_en((gpio_num_t)CAM_PWDN);
    gpio_deep_sleep_hold_en();
  }
  while (digitalRead(PIN_BOTON) == LOW) {
    delay(10);                          // espera a que lo sueltes
  }
  rtc_gpio_pullup_en((gpio_num_t)PIN_BOTON);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_BOTON);
  esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_BOTON, 0);
  Serial.println("Durmiendo: pulsa el botón");
  Serial.flush();
  esp_deep_sleep_start();
}

void guardar(fs::FS& tarjeta, camera_fb_t* fb) {
  Preferences prefs;
  prefs.begin("boton", false);
  uint32_t n = prefs.getUInt("n", 0) + 1;
  char ruta[24];
  snprintf(ruta, sizeof ruta, "/img_%04lu.jpg", (unsigned long)n);
  File f = tarjeta.open(ruta, FILE_WRITE);
  if (f && f.write(fb->buf, fb->len) == fb->len) {
    prefs.putUInt("n", n);
    Serial.printf("%s: %u bytes\n", ruta, fb->len);
  }
  f.close();
  prefs.end();
}

void setup() {
  int64_t t0 = esp_timer_get_time();
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  if (CAM_PWDN >= 0) {
    gpio_hold_dis((gpio_num_t)CAM_PWDN);
  }
  bool porBoton = esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_EXT0;
  if (!porBoton) {
    dormir();                           // encendido: solo prepararse
  }
  if (iniciarCamara(PIXFORMAT_JPEG, FRAMESIZE_XGA, 1, 10) != ESP_OK) {
    dormir();
  }
  if (USAR_FLASH && LED_FLASH >= 0) {
    pinMode(LED_FLASH, OUTPUT);
    digitalWrite(LED_FLASH, HIGH);
  }
  for (int i = 0; i < DESCARTES; i++) {
    camera_fb_t* viejo = esp_camera_fb_get();
    if (viejo) {
      esp_camera_fb_return(viejo);
    }
  }
  camera_fb_t* fb = esp_camera_fb_get();
  if (USAR_FLASH && LED_FLASH >= 0) {
    digitalWrite(LED_FLASH, LOW);
  }
  int64_t t1 = esp_timer_get_time();
  // La SD se monta con el botón suelto: en la ESP32-CAM el GPIO13 es
  // también DAT3 de la tarjeta.
  while (digitalRead(PIN_BOTON) == LOW) {
    delay(10);
  }
  fs::FS* tarjeta = montarSD();
  if (fb && tarjeta) {
    guardar(*tarjeta, fb);
  }
  if (fb) {
    esp_camera_fb_return(fb);
  }
  Serial.printf("Pulsación -> foto: %lld ms\n", (t1 - t0) / 1000);
  dormir();
}

void loop() {}
