// Capítulo 67, proyecto 67e: seguidor de línea con cámara.
// La cámara mira al suelo por delante del robot. En la franja inferior
// (FILAS filas, en 3 bandas) se buscan los píxeles más oscuros que el
// umbral de Otsu; el centroide de cada banda da el error, y un PD
// reparte la velocidad entre los dos motores (DRV8833).
#include <Arduino.h>
#include "placa_camara.h"
#include "vision.h"

constexpr int ANCHO = 160, ALTO = 120, N = ANCHO * ALTO;
constexpr int FILAS = 60, BANDAS = 3, MIN_PIXELES = 40;
// Pines del DRV8833: AIN1, AIN2 (motor izquierdo), BIN1, BIN2.
#if CONFIG_IDF_TARGET_ESP32
constexpr int PINES_MOTOR[4] = {13, 15, 14, 2};  // ver advertencias
#else
constexpr int PINES_MOTOR[4] = {1, 2, 4, 5};     // D0, D1, D3, D4
#endif
constexpr float BASE = 0.45f;          // velocidad de crucero (0-1)
constexpr float KP = 0.6f, KD = 0.25f;
constexpr float PESO_LEJOS = 0.35f;    // anticipa las curvas

vision::Banda bandas[BANDAS];
uint32_t hist[256];
float errorAnterior = 0.0f;

// v en [-1, 1]: PWM en una entrada y la otra a 0 (rueda libre).
void motor(int a, int b, float v) {
  uint32_t d = uint32_t(fabsf(constrain(v, -1.0f, 1.0f)) * 255.0f);
  ledcWrite(PINES_MOTOR[a], v > 0 ? d : 0);
  ledcWrite(PINES_MOTOR[b], v < 0 ? d : 0);
}

void setup() {
  Serial.begin(115200);
  for (int p : PINES_MOTOR) {
    ledcAttach(p, 20000, 8);           // 20 kHz: fuera del oído
    ledcWrite(p, 0);
  }
  iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_QQVGA, 2);
}

void loop() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb) {
    motor(0, 1, 0);
    motor(2, 3, 0);
    delay(100);
    return;
  }
  int64_t t0 = esp_timer_get_time();
  vision::histograma(fb->buf, N, hist);
  int t = vision::umbralOtsu(hist);   // se adapta a la luz
  vision::bandasLinea(fb->buf, ANCHO, ALTO, FILAS, BANDAS, t, bandas);
  esp_camera_fb_return(fb);
  int64_t t1 = esp_timer_get_time();
  if (bandas[0].cuenta < MIN_PIXELES) {
    motor(0, 1, 0);                    // sin línea: para
    motor(2, 3, 0);
    return;
  }
  float cerca = vision::errorBanda(bandas[0], ANCHO);
  float lejos = bandas[BANDAS - 1].cuenta >= MIN_PIXELES
                    ? vision::errorBanda(bandas[BANDAS - 1], ANCHO)
                    : cerca;
  float e = (1 - PESO_LEJOS) * cerca + PESO_LEJOS * lejos;
  float giro = KP * e + KD * (e - errorAnterior);
  errorAnterior = e;
  motor(0, 1, BASE + giro);            // línea a la derecha (e > 0):
  motor(2, 3, BASE - giro);            // acelera la rueda izquierda
  static uint32_t informe = 0;
  if (millis() - informe > 500) {
    informe = millis();
    Serial.printf("t=%d e=%+.2f giro=%+.2f | visión %lld us\n", t, e,
                  giro, t1 - t0);
  }
}
