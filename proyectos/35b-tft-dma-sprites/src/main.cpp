// Capítulo 35 — Sprites y doble búfer con DMA en una TFT.
// La imagen (fondo y pelotas que rebotan) se dibuja por franjas de
// 240 x 40 en un sprite en RAM. Modo 0: un sprite y envío que
// espera. Modo 1: dos sprites; mientras el DMA envía uno, la CPU
// dibuja el otro. Cada 5 s cambia de modo e imprime las imágenes/s.
#include <Arduino.h>
#include "pantalla.h"

LGFX tft;
LGFX_Sprite franja[2] = {LGFX_Sprite(&tft), LGFX_Sprite(&tft)};
constexpr int ANCHO = 240, ALTO = 320, ALTO_FRANJA = 40;

struct Pelota { float x, y, vx, vy; int r; uint16_t color; };
Pelota pelotas[6];

void mover() {
  for (auto &p : pelotas) {
    p.x += p.vx; p.y += p.vy;
    if (p.x < p.r || p.x > ANCHO - p.r) p.vx = -p.vx;
    if (p.y < p.r || p.y > ALTO - p.r) p.vy = -p.vy;
  }
}

// Dibuja en el sprite la parte de la imagen que va de y0 a y0+40
void dibujarFranja(LGFX_Sprite &s, int y0) {
  for (int y = 0; y < ALTO_FRANJA; y++) {          // degradado
    const uint8_t v = (y0 + y) * 255 / ALTO;
    s.drawFastHLine(0, y, ANCHO, tft.color565(0, v / 3, v / 2));
  }
  for (auto &p : pelotas) {     // coordenadas relativas a la franja
    if (p.y + p.r >= y0 && p.y - p.r < y0 + ALTO_FRANJA) {
      s.fillCircle((int)p.x, (int)p.y - y0, p.r, p.color);
    }
  }
}

void imagenSinDMA() {
  for (int y0 = 0; y0 < ALTO; y0 += ALTO_FRANJA) {
    dibujarFranja(franja[0], y0);
    franja[0].pushSprite(0, y0);     // la CPU espera al envío
  }
}

void imagenConDMA() {
  int k = 0;
  tft.startWrite();                  // se toma el bus una vez
  for (int y0 = 0; y0 < ALTO; y0 += ALTO_FRANJA) {
    dibujarFranja(franja[k], y0);    // la CPU dibuja en k...
    // ...y lo entrega al DMA; pushImageDMA espera a que termine
    // el envío anterior antes de empezar este
    tft.pushImageDMA(0, y0, ANCHO, ALTO_FRANJA,
                     (lgfx::swap565_t *)franja[k].getBuffer());
    k ^= 1;                          // la próxima vez, el otro
  }
  tft.endWrite();                    // espera al último envío
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_BL, 5000, 8);
  ledcWrite(PIN_BL, 255);
  tft.init();
  for (auto &s : franja) {
    s.setColorDepth(16);             // RGB565: 2 bytes por píxel
    if (!s.createSprite(ANCHO, ALTO_FRANJA)) {
      Serial.println("Sin memoria para el sprite");
    }
  }
  Serial.printf("Cada sprite: %d B; libre: %lu B\n",
                ANCHO * ALTO_FRANJA * 2, ESP.getFreeHeap());
  const uint16_t colores[] = {TFT_RED, TFT_GREEN, TFT_YELLOW,
                              TFT_MAGENTA, TFT_CYAN, TFT_WHITE};
  for (int i = 0; i < 6; i++) {
    pelotas[i] = {30.0f + 30 * i, 40.0f + 40 * i, 2.0f + i % 3,
                  3.0f - i % 2, 10 + 2 * i, colores[i]};
  }
}

void loop() {
  static int modo = 0;
  static uint32_t imagenes = 0, t0 = millis();
  mover();
  if (modo == 0) imagenSinDMA();
  else imagenConDMA();
  imagenes++;
  if (millis() - t0 >= 5000) {
    Serial.printf("Modo %s: %.1f imagenes/s\n",
                  modo ? "con DMA y doble búfer" : "sin DMA",
                  imagenes * 1000.0f / (millis() - t0));
    modo ^= 1;
    imagenes = 0;
    t0 = millis();
  }
}
