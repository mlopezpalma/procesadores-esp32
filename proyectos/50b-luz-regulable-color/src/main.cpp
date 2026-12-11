// 50b — Dos luces en un nodo Matter: regulable y de color.
// Endpoint 1: Dimmable Light (clusters On/Off y Level Control) sobre
// un LED externo con PWM. Endpoint 2: Color Light (además, Color
// Control) sobre el LED RGB de la placa. Un controlador ve dos
// luces independientes del mismo nodo.
#include <Arduino.h>
#include <Matter.h>
#include "matter_comun.h"

#if CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_LED = 4;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_LED = 18;
#else
constexpr uint8_t PIN_LED = 10;     // ESP32-H2
#endif
constexpr uint32_t PWM_HZ = 5000;   // sin parpadeo visible
constexpr uint8_t PWM_BITS = 8;     // 0..255, como CurrentLevel

MatterDimmableLight regulable;
MatterColorLight color;

// Level Control usa 1..254; aquí se pasa tal cual al PWM.
bool alCambiarRegulable(bool encendida, uint8_t nivel) {
  ledcWrite(PIN_LED, encendida ? nivel : 0);
  Serial.printf("EP1 on=%d nivel=%u\n", encendida, nivel);
  return true;
}

// El color llega en HSV; el núcleo lo pasa a RGB para el LED.
bool alCambiarColor(bool encendida, espHsvColor_t hsv) {
  espRgbColor_t rgb = espHsvColorToRgbColor(hsv);
  if (!encendida) rgb = {0, 0, 0};
  rgbLedWrite(RGB_BUILTIN, rgb.r, rgb.g, rgb.b);
  Serial.printf("EP2 on=%d H=%u S=%u V=%u -> R=%u G=%u B=%u\n",
                encendida, hsv.h, hsv.s, hsv.v, rgb.r, rgb.g, rgb.b);
  return true;
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_LED, PWM_HZ, PWM_BITS);   // API 3.x de LEDC
  elegirRed();
  regulable.begin(false, 128);             // apagada, nivel medio
  regulable.onChange(alCambiarRegulable);
  color.begin(false, {170, 254, 128});     // azul, medio brillo
  color.onChange(alCambiarColor);
  identidad("Luces 50b");
  Matter.begin();
  mostrarCodigos();
  matterWaitUntilReady();
  regulable.updateAccessory();
  color.updateAccessory();
}

void loop() {
  matterRestartIfNoFabric();
  delay(50);
}
