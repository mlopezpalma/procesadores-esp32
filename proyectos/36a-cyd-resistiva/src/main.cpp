// Capítulo 36 — Pantalla táctil resistiva (XPT2046) en el CYD:
// lectura de X, Y, Z1 y Z2, calibración afín con tres puntos
// guardada en NVS, presión y gestos. Dibuja con el dedo.
#include <Arduino.h>
#include <Preferences.h>
#include "calibracion.h"
#include "gestos.h"
#include "pantalla.h"
#include "xpt2046.h"

constexpr uint16_t UMBRAL_Z1 = 80;   // por debajo: no hay dedo
constexpr float R_CAPA_X = 300.0f;   // Ω, SUPUESTO: mídelo
constexpr uint32_t PERIODO_MS = 10;  // 100 muestras por segundo
constexpr int8_t PIN_BOOT = 0;       // pulsado al arrancar: recalibra

#if CONFIG_IDF_TARGET_ESP32
SPIClass busTactil(VSPI);            // SPI3 en el ESP32
#else
SPIClass busTactil(HSPI);            // SPI3 en el S3
#endif
Pantalla lcd;
Xpt2046 tactil(busTactil, T_CS, T_SPI_HZ);
Preferences nvs;
Afin cal;
Gestos gestos;
const char* NOMBRE[] = {"nada", "toque", "larga", "arrastre",
                        "izquierda", "derecha", "arriba", "abajo"};

bool hayDedo(Xpt2046::Lectura& l) {
  l = tactil.leerTodo();
  return l.z1 >= UMBRAL_Z1;
}

// Espera un toque firme de 100 ms, promedia 16 lecturas y
// espera a que se levante el dedo.
void tomarPunto(float& xr, float& yr) {
  Xpt2046::Lectura l;
  while (!hayDedo(l)) delay(5);
  delay(100);
  float sx = 0, sy = 0;
  for (int i = 0; i < 16; i++) {
    hayDedo(l);
    sx += l.x;
    sy += l.y;
    delay(5);
  }
  xr = sx / 16;
  yr = sy / 16;
  uint32_t t = millis();
  while (millis() - t < 300) if (hayDedo(l)) t = millis();
}

// Tres cruces al 10 %, 50 % y 90 %: lejos entre sí y no alineadas.
bool calibrar() {
  const int w = lcd.width(), h = lcd.height();
  const float xs[3] = {0.1f * w, 0.9f * w, 0.5f * w};
  const float ys[3] = {0.1f * h, 0.5f * h, 0.9f * h};
  float xr[3], yr[3];
  for (int i = 0; i < 3; i++) {
    lcd.fillScreen(TFT_BLACK);
    lcd.drawCenterString("Toca el centro de la cruz", w / 2, h / 2);
    lcd.drawFastHLine(xs[i] - 10, ys[i], 21, TFT_WHITE);
    lcd.drawFastVLine(xs[i], ys[i] - 10, 21, TFT_WHITE);
    tomarPunto(xr[i], yr[i]);
    Serial.printf("CAL %d %d %d %.1f %.1f\n", i, (int)xs[i],
                  (int)ys[i], xr[i], yr[i]);
  }
  if (!calcularAfin(xr, yr, xs, ys, cal)) return false;
  nvs.putBytes("afin", &cal, sizeof(cal));
  Serial.printf("a=%.6f b=%.6f c=%.2f d=%.6f e=%.6f f=%.2f\n",
                cal.a, cal.b, cal.c, cal.d, cal.e, cal.f);
  return true;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  lcd.init();
  lcd.setRotation(1);                // apaisada: 320 × 240
  lcd.setBrightness(200);
  busTactil.begin(T_CLK, T_DO, T_DIN, T_CS);
  tactil.begin();
  pinMode(T_IRQ, INPUT);             // PENIRQ: baja al tocar
  nvs.begin("tactil");
  bool hay = nvs.getBytes("afin", &cal, sizeof(cal)) == sizeof(cal);
  if (!hay || digitalRead(PIN_BOOT) == LOW) {
    while (!calibrar()) Serial.println("puntos alineados: repite");
  }
  lcd.fillScreen(TFT_BLACK);
  lcd.drawString("Dibuja. Desliza para borrar.", 4, 4);
}

void loop() {
  static uint32_t tPrevio = 0, tInforme = 0;
  const uint32_t ahora = millis();
  if (ahora - tPrevio < PERIODO_MS) return;
  tPrevio = ahora;

  Xpt2046::Lectura l;
  const bool toca = hayDedo(l);
  float xs = 0, ys = 0;
  if (toca) aplicarAfin(cal, l.x, l.y, xs, ys);
  const Gesto g = gestos.actualizar(ahora, toca, xs, ys);

  if (toca) lcd.fillCircle(xs, ys, 2, TFT_YELLOW);
  if (g == IZQUIERDA || g == DERECHA) {
    lcd.fillScreen(TFT_BLACK);       // borrar con un deslizamiento
  }
  if (g != NADA && g != ARRASTRE) {
    Serial.printf("%lu ms  gesto: %s\n", ahora, NOMBRE[g]);
  }
  if (toca && ahora - tInforme > 500) {
    tInforme = ahora;
    Serial.printf("crudo %4u %4u  px %5.1f %5.1f  Z1 %4u Z2 %4u"
                  "  R %.0f ohm  IRQ %d\n", l.x, l.y, xs, ys, l.z1,
                  l.z2, Xpt2046::resistencia(l, R_CAPA_X),
                  digitalRead(T_IRQ));
  }
}
