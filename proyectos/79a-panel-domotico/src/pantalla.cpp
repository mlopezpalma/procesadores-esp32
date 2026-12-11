// Puerto de LVGL 9.6 para el Waveshare de 4,3": el búfer de
// fotograma (800 × 480, RGB565) está en PSRAM y lo barre el DMA del
// periférico LCD sin parar (proyecto 36e). LVGL dibuja en un búfer
// parcial de SRAM interna y flush_cb lo copia al fotograma.
#include "pantalla.h"
#include <Arduino.h>
#include <bb_captouch.h>
#include <esp_heap_caps.h>
#include "panel_rgb.h"
#include "placa.h"

constexpr int LINEAS_BUFER = 40;   // 800 × 40 × 2 B = 64 000 B
static esp_lcd_panel_handle_t panel;
static BBCapTouch tactil;
static uint32_t ultimoToque = 0;

// La copia es síncrona: al volver, el búfer ya está libre.
static void volcar(lv_display_t* d, const lv_area_t* a, uint8_t* px) {
  esp_lcd_panel_draw_bitmap(panel, a->x1, a->y1, a->x2 + 1,
                            a->y2 + 1, px);
  lv_display_flush_ready(d);
}

static void leerTactil(lv_indev_t*, lv_indev_data_t* datos) {
  TOUCHINFO ti{};
  if (tactil.getSamples(&ti) && ti.count > 0) {
    datos->point.x = min<int>(ti.x[0], ANCHO - 1);
    datos->point.y = min<int>(ti.y[0], ALTO - 1);
    datos->state = LV_INDEV_STATE_PRESSED;
    ultimoToque = millis();
  } else {
    datos->state = LV_INDEV_STATE_RELEASED;
  }
}

static uint32_t reloj() { return millis(); }

void pantallaIniciar() {
  placaIniciar();
  panel = crearPanelRgb();
  if (tactil.init(SDA_I2C, SCL_I2C, -1, TP_INT) != CT_SUCCESS) {
    Serial.println("GT911 no responde");
  }
  lv_init();
  lv_tick_set_cb(reloj);
  lv_display_t* d = lv_display_create(ANCHO, ALTO);
  const size_t bytes = ANCHO * LINEAS_BUFER * 2;
  void* buf = heap_caps_malloc(bytes, MALLOC_CAP_INTERNAL |
                                          MALLOC_CAP_8BIT);
  lv_display_set_buffers(d, buf, nullptr, bytes,
                         LV_DISPLAY_RENDER_MODE_PARTIAL);
  lv_display_set_flush_cb(d, volcar);
  lv_indev_t* t = lv_indev_create();
  lv_indev_set_type(t, LV_INDEV_TYPE_POINTER);
  lv_indev_set_read_cb(t, leerTactil);
  ultimoToque = millis();
}

uint32_t pantallaUltimoToque() { return ultimoToque; }
