// Puerto de LVGL 9: tick, controlador de pantalla con dos búferes
// parciales y DMA, y controlador de entrada táctil.
#include "lv_puerto.h"
#include <Arduino.h>
#include <Preferences.h>
#include <esp_heap_caps.h>
#include "calibracion.h"
#include "pantalla.h"
#include "xpt2046.h"

constexpr int LINEAS = LV_ALTO / 10;          // 24 líneas por búfer
constexpr uint32_t BYTES_BUF = LV_ANCHO * LINEAS * 2;
constexpr uint16_t UMBRAL_Z1 = 80;            // como en 36a
// Calibración por defecto (un CYD); la buena la guarda 36a en NVS
constexpr Afin CAL_DEFECTO = {0.0862f, 0.0f, -21.6f,
                              0.0f, -0.0667f, 260.0f};

static Pantalla lcd;
#if CONFIG_IDF_TARGET_ESP32
static SPIClass busTactil(VSPI);
#else
static SPIClass busTactil(HSPI);
#endif
static Xpt2046 tactil(busTactil, T_CS, T_SPI_HZ);
static Afin cal = CAL_DEFECTO;
static LvEstadisticas est;

static uint32_t tickMs() { return millis(); }

// LVGL entrega un rectángulo ya dibujado en px (RGB565 del ESP32,
// byte bajo primero). El ILI9341 espera el byte alto primero.
static void alVolcar(lv_display_t* d, const lv_area_t* a,
                     uint8_t* px) {
  const uint32_t t0 = micros();
  const uint32_t w = lv_area_get_width(a);
  const uint32_t h = lv_area_get_height(a);
  lv_draw_rgb565_swap(px, w * h);
  lcd.setAddrWindow(a->x1, a->y1, w, h);
  // Arranca el DMA y vuelve: espera al DMA anterior, si lo hay
  lcd.writePixelsDMA(reinterpret_cast<lgfx::swap565_t*>(px), w * h);
  lv_display_flush_ready(d);          // LVGL ya puede usar el otro
  est.volcados++;
  est.pixeles += w * h;
  est.usVolcado += micros() - t0;
}

// LVGL pregunta por el táctil cada LV_DEF_REFR_PERIOD ms.
static void alLeer(lv_indev_t*, lv_indev_data_t* datos) {
  const Xpt2046::Lectura l = tactil.leerTodo();
  if (l.z1 < UMBRAL_Z1) {
    datos->state = LV_INDEV_STATE_RELEASED;
    return;
  }
  float xs, ys;
  aplicarAfin(cal, l.x, l.y, xs, ys);
  datos->point.x = constrain((int)xs, 0, LV_ANCHO - 1);
  datos->point.y = constrain((int)ys, 0, LV_ALTO - 1);
  datos->state = LV_INDEV_STATE_PRESSED;
}

void lvPuertoIniciar() {
  lcd.init();
  lcd.setRotation(1);                 // 320 × 240
  lcd.setBrightness(200);
  lcd.startWrite();                   // el bus es solo de la pantalla
  busTactil.begin(T_CLK, T_DO, T_DIN, T_CS);
  tactil.begin();
  Preferences nvs;
  nvs.begin("tactil", true);          // calibración de 36a, si hay
  nvs.getBytes("afin", &cal, sizeof(cal));
  nvs.end();

  lv_init();
  lv_tick_set_cb(tickMs);
  lv_display_t* d = lv_display_create(LV_ANCHO, LV_ALTO);
  // Dos búferes en SRAM interna capaz de DMA (no en PSRAM)
  void* b1 = heap_caps_malloc(BYTES_BUF, MALLOC_CAP_DMA);
  void* b2 = heap_caps_malloc(BYTES_BUF, MALLOC_CAP_DMA);
  lv_display_set_buffers(d, b1, b2, BYTES_BUF,
                         LV_DISPLAY_RENDER_MODE_PARTIAL);
  lv_display_set_flush_cb(d, alVolcar);

  lv_indev_t* t = lv_indev_create();
  lv_indev_set_type(t, LV_INDEV_TYPE_POINTER);
  lv_indev_set_read_cb(t, alLeer);
}

LvEstadisticas lvPuertoLeerYBorrar() {
  LvEstadisticas e = est;
  est = {};
  return e;
}
