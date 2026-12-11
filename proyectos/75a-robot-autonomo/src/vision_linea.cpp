// Tarea de visión (núcleo 1, prioridad baja): cada fotograma de 160 ×
// 120 en grises se umbraliza con Otsu y en la franja inferior se busca
// la línea en 3 bandas (vision.h del 67e). El error mezcla la banda
// cercana y la lejana y se publica con la hora de la captura.
#include "compartido.h"
#include "placa_camara.h"
#include "vision.h"

constexpr int ANCHO = 160, ALTO = 120, N = ANCHO * ALTO;
constexpr int FILAS = 60, BANDAS = 3, MIN_PIXELES = 40;
constexpr float PESO_LEJOS = 0.35f;    // anticipa las curvas

void tareaVision(void*) {
  if (iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_QQVGA, 2) !=
      ESP_OK) {
    vTaskDelete(nullptr);  // sin cámara: el comportamiento dará fallo
  }
  static uint32_t hist[256];
  vision::Banda bandas[BANDAS];
  for (;;) {
    camera_fb_t* fb = esp_camera_fb_get();   // espera al fotograma
    if (!fb) continue;
    const int32_t tCaptura = millis();
    const int64_t t0 = esp_timer_get_time();
    vision::histograma(fb->buf, N, hist);
    const int umbral = vision::umbralOtsu(hist);
    vision::bandasLinea(fb->buf, ANCHO, ALTO, FILAS, BANDAS, umbral,
                        bandas);
    esp_camera_fb_return(fb);
    const bool vista = bandas[0].cuenta >= MIN_PIXELES;
    float e = 0;
    if (vista) {
      const float cerca = vision::errorBanda(bandas[0], ANCHO);
      const vision::Banda& lej = bandas[BANDAS - 1];
      const float lejos = lej.cuenta >= MIN_PIXELES
                              ? vision::errorBanda(lej, ANCHO)
                              : cerca;
      // errorBanda da + con la línea a la derecha; aquí + es izquierda
      e = -((1 - PESO_LEJOS) * cerca + PESO_LEJOS * lejos);
    }
    const uint32_t us = esp_timer_get_time() - t0;
    conCerrojo([&] {
      comp.lineaVista = vista;
      comp.eLinea = e;
      comp.tLinea = tCaptura;
      maximo(comp.usVision, us);
    });
  }
}
