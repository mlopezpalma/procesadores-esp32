// Capítulo 35 — Medidor analógico animado con fuente suavizada,
// repartido entre los dos núcleos (ESP32 y S3):
//   núcleo 0: tarea de datos; «sensor» simulado a 1 kHz con un
//             filtro FIR de 64 coeficientes;
//   núcleo 1: loop(), que dibuja el medidor en un sprite y lo envía.
// Se comunican con una cola de un solo hueco (xQueueOverwrite): el
// dibujo siempre toma el último valor y nunca espera al otro núcleo.
// En C3, C6, H2 y S2 (un núcleo) el mismo programa funciona, pero
// las dos tareas se reparten el único núcleo.
#include <Arduino.h>
#include <LittleFS.h>
#include "pantalla.h"

LGFX tft;
LGFX_Sprite medidor(&tft);
constexpr int LADO = 200;                  // sprite de 200 x 200
constexpr int CX = LADO / 2, CY = LADO / 2 + 10, R = 90;
constexpr float V_MIN = 0, V_MAX = 50;     // escala: 0..50 °C
constexpr float AN = 135, BARRIDO = 270;   // inicio y barrido, grados

QueueHandle_t buzon;                       // un hueco: el último
struct Dato { float valor; uint32_t muestras; };

// ------------------------------------------------ núcleo 0: datos
void tareaDatos(void *) {
  constexpr int TAPS = 64;
  float h[TAPS], x[TAPS] = {0};
  for (int i = 0; i < TAPS; i++) h[i] = 1.0f / TAPS;  // media móvil
  uint32_t n = 0;
  TickType_t despertar = xTaskGetTickCount();
  for (;;) {
    // señal lenta + ruido, como un sensor de temperatura ruidoso
    const float t = n * 0.001f;
    const float bruto = 25 + 15 * sinf(0.3f * t) + random(-300, 300)
                        / 100.0f;
    for (int i = TAPS - 1; i > 0; i--) x[i] = x[i - 1];
    x[0] = bruto;
    float y = 0;
    for (int i = 0; i < TAPS; i++) y += h[i] * x[i];
    Dato d = {y, ++n};
    xQueueOverwrite(buzon, &d);            // nunca bloquea
    vTaskDelayUntil(&despertar, pdMS_TO_TICKS(1));   // 1 kHz
  }
}

// ------------------------------------------------ núcleo 1: dibujo
float aAngulo(float v) {
  v = constrain(v, V_MIN, V_MAX);
  return AN + BARRIDO * (v - V_MIN) / (V_MAX - V_MIN);
}

void dibujarMedidor(float v) {
  medidor.fillSprite(TFT_BLACK);
  medidor.fillArc(CX, CY, R - 12, R, AN, AN + BARRIDO, TFT_DARKGREY);
  medidor.fillArc(CX, CY, R - 12, R, AN, aAngulo(v),
                  v > 40 ? TFT_RED : TFT_GREEN);
  for (int k = 0; k <= 10; k++) {                // marcas cada 5 °C
    const float a = (AN + BARRIDO * k / 10) * DEG_TO_RAD;
    medidor.drawLine(CX + (R - 20) * cosf(a), CY + (R - 20) * sinf(a),
                     CX + (R - 14) * cosf(a), CY + (R - 14) * sinf(a),
                     TFT_WHITE);
  }
  const float a = aAngulo(v) * DEG_TO_RAD;       // la aguja
  medidor.drawWedgeLine(CX, CY, CX + (R - 22) * cosf(a),
                        CY + (R - 22) * sinf(a), 5, 1, TFT_ORANGE);
  medidor.fillSmoothCircle(CX, CY, 7, TFT_LIGHTGREY);
  medidor.drawString(String(v, 1), CX, CY + 52);  // Sans48
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_BL, 5000, 8);
  ledcWrite(PIN_BL, 255);
  tft.init();
  tft.fillScreen(TFT_BLACK);
  if (!LittleFS.begin()) Serial.println("Sube data/ con uploadfs");
  tft.loadFont(LittleFS, "/Sans24.vlw");    // título, una vez
  tft.setTextDatum(textdatum_t::middle_center);
  tft.drawString("Temperatura (°C)", 120, 30);
  tft.unloadFont();
  medidor.setColorDepth(16);
  if (!medidor.createSprite(LADO, LADO)) {
    Serial.println("Sin memoria para el sprite");
  }
  // la fuente grande se carga una vez: cada carácter se lee de
  // LittleFS al dibujarlo, pero la tabla de glifos queda en RAM
  medidor.loadFont(LittleFS, "/Sans48.vlw");
  medidor.setTextDatum(textdatum_t::middle_center);
  buzon = xQueueCreate(1, sizeof(Dato));
  // núcleo 0, prioridad 2 (por encima de loop, que tiene 1)
  xTaskCreatePinnedToCore(tareaDatos, "datos", 4096, nullptr, 2,
                          nullptr, 0);
  Serial.printf("loop() corre en el núcleo %d\n", xPortGetCoreID());
}

void loop() {
  static uint32_t imagenes = 0, t0 = millis(), ultimas = 0;
  Dato d;
  if (xQueuePeek(buzon, &d, pdMS_TO_TICKS(50)) != pdTRUE) return;
  dibujarMedidor(d.valor);
  medidor.pushSprite(20, 60);                    // centrado en 240
  imagenes++;
  if (millis() - t0 >= 2000) {
    Serial.printf("%.1f imagenes/s; %lu muestras/s; valor %.2f\n",
                  imagenes * 1000.0f / (millis() - t0),
                  (d.muestras - ultimas) * 1000 / (millis() - t0),
                  d.valor);
    ultimas = d.muestras;
    imagenes = 0;
    t0 = millis();
  }
}
