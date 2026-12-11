// Capítulo 67, proyecto 67d: seguimiento de un color con un servo.
// La cámara da RGB565 QQVGA; se marcan los píxeles cuyo matiz cae en
// el rango (rojo por defecto), se busca la mancha mayor y un servo
// de giro la centra con un control proporcional.
#include <Arduino.h>
#include "placa_camara.h"
#include "vision.h"

constexpr int ANCHO = 160, ALTO = 120, N = ANCHO * ALTO;
// Rojo: el matiz da la vuelta por 0 (de 340° a 20°).
constexpr vision::RangoColor ROJO = {340, 20, 120, 80};
constexpr int AREA_MIN = 30;
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SERVO = 14;         // libre sin tarjeta SD
#else
constexpr int PIN_SERVO = 4;          // D3 de la XIAO ESP32S3 Sense
#endif
constexpr float KP = 0.05f;           // grados por píxel de error
constexpr int MAX_ETIQUETAS = 2048;   // y otras tantas manchas

uint8_t* mascara;
uint16_t *etiquetas, *padre;
vision::Mancha* lista;                // en PSRAM: 2048 x 40 B
float angulo = 90.0f;

// Servo a 50 Hz con 14 bits: 0,5 ms (0°) a 2,5 ms (180°).
void moverServo(float grados) {
  float ms = 0.5f + 2.0f * grados / 180.0f;
  ledcWrite(PIN_SERVO, uint32_t(ms / 20.0f * 16383.0f));
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_SERVO, 50, 14);
  moverServo(angulo);
  if (iniciarCamara(PIXFORMAT_RGB565, FRAMESIZE_QQVGA, 2) != ESP_OK) {
    return;
  }
  mascara = (uint8_t*)ps_malloc(N);
  etiquetas = (uint16_t*)ps_malloc(N * sizeof(uint16_t));
  padre = (uint16_t*)malloc(MAX_ETIQUETAS * sizeof(uint16_t));
  lista = (vision::Mancha*)ps_malloc(MAX_ETIQUETAS *
                                     sizeof(vision::Mancha));
}

void loop() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb || !mascara) {
    delay(100);
    return;
  }
  int64_t t0 = esp_timer_get_time();
  int marcados = vision::mascaraColor(fb->buf, N, ROJO, mascara);
  esp_camera_fb_return(fb);
  int64_t t1 = esp_timer_get_time();
  int n = vision::manchas(mascara, ANCHO, ALTO, etiquetas, padre,
                          MAX_ETIQUETAS, lista, MAX_ETIQUETAS,
                          AREA_MIN);
  int64_t t2 = esp_timer_get_time();
  int mayor = -1;
  for (int k = 0; k < n; k++) {
    if (mayor < 0 || lista[k].area > lista[mayor].area) {
      mayor = k;
    }
  }
  if (mayor >= 0) {
    float error = lista[mayor].cx() - (ANCHO - 1) / 2.0f;  // píxeles
    // Si el servo gira al revés en tu montaje, cambia el signo.
    angulo = constrain(angulo - KP * error, 0.0f, 180.0f);
    moverServo(angulo);
    Serial.printf("color en (%.1f, %.1f), %d px, servo %.1f° | máscara "
                  "%lld us, manchas %lld us\n", lista[mayor].cx(),
                  lista[mayor].cy(), lista[mayor].area, angulo, t1 - t0,
                  t2 - t1);
  }
  (void)marcados;
}
