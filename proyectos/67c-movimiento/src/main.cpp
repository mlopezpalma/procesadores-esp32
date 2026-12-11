// Capítulo 67, proyecto 67c: detector de movimiento por diferencia
// de fotogramas. Compara cada fotograma QQVGA con el anterior, agrupa
// los píxeles cambiados en manchas y avisa con el LED si la mayor
// supera AREA_ALARMA píxeles.
#include <Arduino.h>
#include "placa_camara.h"
#include "vision.h"

constexpr int ANCHO = 160, ALTO = 120, N = ANCHO * ALTO;
constexpr int UMBRAL = 25;            // diferencia mínima de gris
constexpr int AREA_MIN = 20;          // manchas menores: ruido
constexpr int AREA_ALARMA = 150;
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LED = 33;           // LED rojo, activo a nivel bajo
#elif defined(PLACA_S3_EYE)
constexpr int PIN_LED = 3;            // en drenador abierto (BSP)
#else
constexpr int PIN_LED = 21;           // LED de usuario de la XIAO
#endif
constexpr int MAX_ETIQUETAS = 2048;   // y otras tantas manchas

uint8_t *anterior, *mascara;
uint16_t *etiquetas, *padre;
vision::Mancha* lista;                // en PSRAM: 2048 x 40 B
bool hayAnterior = false;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT_OPEN_DRAIN);  // apagado = suelto (alto)
  digitalWrite(PIN_LED, HIGH);
  if (iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_QQVGA, 2)
      != ESP_OK) {
    return;
  }
  anterior = (uint8_t*)ps_malloc(N);
  mascara = (uint8_t*)ps_malloc(N);
  etiquetas = (uint16_t*)ps_malloc(N * sizeof(uint16_t));
  padre = (uint16_t*)malloc(MAX_ETIQUETAS * sizeof(uint16_t));
  lista = (vision::Mancha*)ps_malloc(MAX_ETIQUETAS *
                                     sizeof(vision::Mancha));
}

void loop() {
  camera_fb_t* fb = esp_camera_fb_get();
  if (!fb || !anterior) {
    delay(100);
    return;
  }
  int64_t t0 = esp_timer_get_time();
  int cambios = hayAnterior
      ? vision::diferencia(anterior, fb->buf, mascara, N, UMBRAL) : 0;
  memcpy(anterior, fb->buf, N);
  esp_camera_fb_return(fb);
  int64_t t1 = esp_timer_get_time();
  int n = hayAnterior ? vision::manchas(mascara, ANCHO, ALTO, etiquetas,
                                        padre, MAX_ETIQUETAS, lista,
                                        MAX_ETIQUETAS, AREA_MIN)
                      : 0;
  int64_t t2 = esp_timer_get_time();
  hayAnterior = true;
  int mayor = -1;
  for (int k = 0; k < n; k++) {
    if (mayor < 0 || lista[k].area > lista[mayor].area) {
      mayor = k;
    }
  }
  bool alarma = mayor >= 0 && lista[mayor].area >= AREA_ALARMA;
  digitalWrite(PIN_LED, alarma ? LOW : HIGH);
  if (alarma) {
    const vision::Mancha& m = lista[mayor];
    Serial.printf("MOVIMIENTO: %d px en (%d,%d)-(%d,%d), centro "
                  "(%.1f, %.1f) | dif %lld us, manchas %lld us\n",
                  m.area, m.xmin, m.ymin, m.xmax, m.ymax, m.cx(),
                  m.cy(),
                  t1 - t0, t2 - t1);
  } else if (n < 0) {
    Serial.println("Demasiadas etiquetas: sube UMBRAL");
  }
  (void)cambios;
}
