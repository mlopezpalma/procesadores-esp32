// vision.cpp — tarea del núcleo 1: captura, zonas de privacidad,
// reducción a 96 × 96, red neuronal y decisión. No toca la red ni la
// tarjeta: entrega fotos y avisos por colas al núcleo 0.
#include <Arduino.h>
#include "compartido.h"
#include "decision.h"
#include "detector.h"
#include "imagen.h"
#include "placa_camara.h"

using namespace vigilancia;

// Zonas que no se deben ver (en píxeles de 320 × 240): por ejemplo,
// la acera de enfrente y la ventana del vecino. Ajústalas a tu sitio.
static const Zona ZONAS[] = {{0, 0, 320, 40}, {260, 40, 60, 80}};
constexpr int N_ZONAS = sizeof(ZONAS) / sizeof(ZONAS[0]);
constexpr uint32_t PERIODO_MS = 200;   // 5 análisis por segundo

static uint8_t* cuadro = nullptr;      // copia enmascarada, en PSRAM
static uint8_t red96[detector::LADO * detector::LADO];

static void entregarFoto(const Decision& d, uint32_t t, float p) {
  int i;
  if (xQueueReceive(fotosLibres, &i, 0) != pdTRUE) return;  // ocupado
  memcpy(fotos[i].pixeles, cuadro, ANCHO * ALTO);
  fotos[i].evento = d.evento();
  fotos[i].t = t;
  fotos[i].p = p;
  fotos[i].numero = d.fotos();
  xQueueSend(fotosLlenas, &i, 0);
}

static void avisar(const Decision& d, bool inicio, uint32_t t,
                   float p, uint32_t ms) {
  Aviso a = {d.evento(), inicio, t, p, d.fotos(),
             inicio ? 0 : (ms - d.tInicio()) / 1000};
  xQueueSend(colaAvisos, &a, 0);
}

static void tareaVision(void*) {
  static Decision decision;
  TickType_t despertar = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&despertar, pdMS_TO_TICKS(PERIODO_MS));
    const uint32_t ms = millis();
    if (estado.privada || !estado.armada) {  // ni se mira la imagen
      if (decision.paso({ms, 0, estado.armada, estado.privada}) & FIN)
        avisar(decision, false, ahoraUtc(), 0, ms);
      estado.persona = false;
      continue;
    }
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) continue;
    memcpy(cuadro, fb->buf, ANCHO * ALTO);
    esp_camera_fb_return(fb);
    enmascarar(cuadro, ANCHO, ALTO, ZONAS, N_ZONAS);
    reducir(cuadro, ANCHO, ALTO, red96, detector::LADO);
    const uint32_t t0 = micros();
    const float p = detector::probabilidad(red96);
    estado.msInferencia = (micros() - t0) / 1000;
    estado.p = p;
    const uint8_t a = decision.paso({ms, p, estado.armada, false});
    estado.persona = decision.activo();
    const uint32_t t = ahoraUtc();
    if (a & INICIO) {
      estado.eventos = decision.evento();
      avisar(decision, true, t, p, ms);
    }
    if (a & FOTO) entregarFoto(decision, t, p);
    if (a & FIN) avisar(decision, false, t, p, ms);
  }
}

bool iniciarVision() {
  if (iniciarCamara(PIXFORMAT_GRAYSCALE, FRAMESIZE_QVGA, 2) != ESP_OK)
    return false;
  cuadro = (uint8_t*)ps_malloc(ANCHO * ALTO);
  if (!cuadro || !detector::iniciar()) return false;
  xTaskCreatePinnedToCore(tareaVision, "vision", 8192, nullptr, 5,
                          nullptr, 1);
  return true;
}
