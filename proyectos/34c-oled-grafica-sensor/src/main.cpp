// Capítulo 34 — Gráfica en tiempo real en una OLED (U8g2).
// Lee una tensión con el ADC (un potenciómetro o una LDR) 50 veces
// por segundo, guarda las 128 últimas muestras en un búfer circular
// y dibuja la curva, con el valor actual, el mínimo y el máximo.
#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22, PIN_ADC = 34;  // ADC1
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9, PIN_ADC = 1;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7, PIN_ADC = 3;
#elif CONFIG_IDF_TARGET_ESP32H2
constexpr int PIN_SDA = 12, PIN_SCL = 22, PIN_ADC = 1;
#endif

U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0);

constexpr int N = 128;                 // una muestra por columna
constexpr uint32_t PERIODO_MS = 20;    // 50 muestras por segundo
constexpr int Y0 = 63, ALTO = 48;      // zona de la gráfica
constexpr int MV_MAX = 3300;           // escala vertical: 0..3,3 V
uint16_t muestras[N];                  // búfer circular, en mV
int cabeza = 0;                        // hueco siguiente = más antigua

int aY(uint16_t mv) {                  // mV -> fila de la pantalla
  return Y0 - (int)((uint32_t)mv * (ALTO - 1) / MV_MAX);
}

void dibujar() {
  uint16_t mn = 0xFFFF, mx = 0;
  for (int i = 0; i < N; i++) {
    mn = min(mn, muestras[i]);
    mx = max(mx, muestras[i]);
  }
  const uint16_t actual = muestras[(cabeza + N - 1) % N];
  oled.clearBuffer();
  oled.setFont(u8g2_font_6x10_tf);
  oled.setCursor(0, 9);
  oled.printf("%4u mV  %u-%u", actual, mn, mx);
  for (int y = Y0 - ALTO + 1; y <= Y0; y += 12) {   // rejilla
    for (int x = 0; x < N; x += 4) oled.drawPixel(x, y);
  }
  // la más antigua a la izquierda: se recorre desde la cabeza
  int yAnt = aY(muestras[cabeza]);
  for (int x = 1; x < N; x++) {
    const int y = aY(muestras[(cabeza + x) % N]);
    oled.drawLine(x - 1, yAnt, x, y);
    yAnt = y;
  }
  oled.sendBuffer();
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  oled.setBusClock(400000);
  oled.begin();
  const uint16_t v0 = analogReadMilliVolts(PIN_ADC);
  for (int i = 0; i < N; i++) muestras[i] = v0;
}

void loop() {
  static uint32_t tMuestra = 0, tDibujo = 0;
  const uint32_t ahora = millis();
  if (ahora - tMuestra >= PERIODO_MS) {          // muestreo
    tMuestra += PERIODO_MS;
    muestras[cabeza] = analogReadMilliVolts(PIN_ADC);
    cabeza = (cabeza + 1) % N;
  }
  if (ahora - tDibujo >= 100) {                  // 10 imágenes/s
    tDibujo = ahora;
    const uint32_t t0 = micros();
    dibujar();
    Serial.printf("dibujo + envío: %lu us\n", micros() - t0);
  }
}
