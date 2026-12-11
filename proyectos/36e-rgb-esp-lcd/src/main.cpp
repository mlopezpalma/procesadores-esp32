// Capítulo 36 — Panel RGB de 800 × 480 con esp_lcd en el S3:
// el búfer de fotograma está en PSRAM y el DMA lo barre sin parar.
// Cuenta los VSYNC por segundo, mide cuánto cuesta copiar una
// pantalla y dibuja los toques del GT911 (bb_captouch).
#include <Arduino.h>
#include <Wire.h>
#include <bb_captouch.h>
#include "panel_rgb.h"

constexpr int8_t SDA_I2C = 8, SCL_I2C = 9, TP_INT = 4;
constexpr uint8_t CH422G_MODO = 0x24, CH422G_SALIDA = 0x38;
constexpr uint8_t EXIO_TP_RST = 1, EXIO_BL = 2, EXIO_LCD_RST = 3;
constexpr uint8_t EXIO_SD_CS = 4;

esp_lcd_panel_handle_t panel;
BBCapTouch tactil;
volatile uint32_t vsyncs = 0;
uint16_t linea[ANCHO];                // una línea en SRAM interna

bool IRAM_ATTR alVsync(esp_lcd_panel_handle_t,
                       const esp_lcd_rgb_panel_event_data_t*, void*) {
  vsyncs++;
  return false;                       // no despierta otra tarea
}

// El CH422G (expansor I2C) lleva la luz y los RESET de la placa.
void escribirCh422g(uint8_t bits) {
  Wire.beginTransmission(CH422G_MODO);
  Wire.write(0x01);                   // salidas activadas
  Wire.endTransmission();
  Wire.beginTransmission(CH422G_SALIDA);
  Wire.write(bits);
  Wire.endTransmission();
}

void prepararPlaca() {
  Wire.begin(SDA_I2C, SCL_I2C, 400000);
  const uint8_t base = (1 << EXIO_BL) | (1 << EXIO_LCD_RST) |
                       (1 << EXIO_SD_CS);
  pinMode(TP_INT, OUTPUT);            // INT bajo durante el RESET:
  digitalWrite(TP_INT, LOW);          // el GT911 elige la 0x5D
  escribirCh422g(base);               // RESET del táctil a 0
  delay(100);
  escribirCh422g(base | (1 << EXIO_TP_RST));
  delay(10);
  pinMode(TP_INT, INPUT);
  delay(50);
}

// Ocho barras verticales: rojo, verde, azul, blanco y sus mezclas.
void dibujarBarras() {
  const uint16_t c[8] = {0xF800, 0x07E0, 0x001F, 0xFFFF,
                         0xFFE0, 0x07FF, 0xF81F, 0x0000};
  for (int x = 0; x < ANCHO; x++) linea[x] = c[x / (ANCHO / 8)];
  for (int y = 0; y < ALTO; y++) {
    esp_lcd_panel_draw_bitmap(panel, 0, y, ANCHO, y + 1, linea);
  }
}

void setup() {
  Serial.begin(115200);
  prepararPlaca();
  panel = crearPanelRgb();
  esp_lcd_rgb_panel_event_callbacks_t cb = {};
  cb.on_vsync = alVsync;
  esp_lcd_rgb_panel_register_event_callbacks(panel, &cb, nullptr);
  const uint32_t t0 = micros();
  dibujarBarras();
  Serial.printf("Copiar una pantalla: %lu µs\n", micros() - t0);
  if (tactil.init(SDA_I2C, SCL_I2C, -1, TP_INT) != CT_SUCCESS) {
    Serial.println("GT911 no responde");
  }
}

void loop() {
  static uint32_t tSeg = millis(), vPrevio = 0;
  if (millis() - tSeg >= 1000) {      // VSYNC por segundo = fps
    tSeg += 1000;
    const uint32_t v = vsyncs;
    Serial.printf("refresco: %lu fotogramas/s\n", v - vPrevio);
    vPrevio = v;
  }
  TOUCHINFO ti{};
  if (tactil.getSamples(&ti)) {
    static uint16_t punto[5 * 5];
    for (auto& p : punto) p = 0xFFFF;
    for (int i = 0; i < ti.count; i++) {
      const int x = min<int>(ti.x[i], ANCHO - 5);
      const int y = min<int>(ti.y[i], ALTO - 5);
      esp_lcd_panel_draw_bitmap(panel, x, y, x + 5, y + 5, punto);
    }
  }
  delay(10);
}
