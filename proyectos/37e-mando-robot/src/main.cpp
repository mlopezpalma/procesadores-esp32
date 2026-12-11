// Capítulo 37 — Mando de un robot: palanca virtual táctil,
// velocidad máxima, botón de parada y la pose del robot en un mapa.
// El enlace es simulado (enlace.cpp); el real va por BLE.
#include <Arduino.h>
#include "enlace.h"
#include "lv_puerto.h"

constexpr int RADIO = 70;              // px de la palanca
static lv_obj_t *base, *pomo, *robot, *lblPose, *sliderVmax;
static Orden orden = {0, 0};
static float vMax = 0.5f;              // m/s

// La palanca: el pomo sigue al dedo dentro del círculo
static void alArrastrar(lv_event_t* e) {
  lv_point_t p;
  lv_indev_get_point(lv_indev_active(), &p);
  lv_area_t a;
  lv_obj_get_coords(base, &a);
  float dx = p.x - (a.x1 + RADIO), dy = p.y - (a.y1 + RADIO);
  const float r = sqrtf(dx * dx + dy * dy);
  if (r > RADIO) { dx *= RADIO / r; dy *= RADIO / r; }
  lv_obj_align(pomo, LV_ALIGN_CENTER, dx, dy);
  orden.v = -dy / RADIO * vMax;        // arriba = adelante
  orden.w = -dx / RADIO * 2.0f;        // izquierda = giro positivo
  if (lv_event_get_code(e) == LV_EVENT_RELEASED) {
    lv_obj_align(pomo, LV_ALIGN_CENTER, 0, 0);
    orden = {0, 0};
  }
}

static void alParar(lv_event_t*) { orden = {0, 0}; }

static void alVmax(lv_event_t* e) {
  lv_obj_t* s = (lv_obj_t*)lv_event_get_target(e);
  vMax = lv_slider_get_value(s) / 100.0f;
}

static void crearInterfaz() {
  lv_obj_t* pant = lv_screen_active();
  base = lv_obj_create(pant);
  lv_obj_set_size(base, 2 * RADIO, 2 * RADIO);
  lv_obj_set_style_radius(base, LV_RADIUS_CIRCLE, 0);
  lv_obj_align(base, LV_ALIGN_LEFT_MID, 8, 0);
  lv_obj_remove_flag(base, LV_OBJ_FLAG_SCROLLABLE);
  lv_obj_add_event_cb(base, alArrastrar, LV_EVENT_PRESSING, nullptr);
  lv_obj_add_event_cb(base, alArrastrar, LV_EVENT_RELEASED, nullptr);
  pomo = lv_obj_create(base);
  lv_obj_set_size(pomo, 40, 40);
  lv_obj_set_style_radius(pomo, LV_RADIUS_CIRCLE, 0);
  lv_obj_set_style_bg_color(pomo, lv_palette_main(LV_PALETTE_BLUE), 0);
  lv_obj_remove_flag(pomo, LV_OBJ_FLAG_CLICKABLE);  // el dedo, a base
  lv_obj_center(pomo);

  lv_obj_t* mapa = lv_obj_create(pant);       // 2 m × 2 m
  lv_obj_set_size(mapa, 140, 140);
  lv_obj_align(mapa, LV_ALIGN_TOP_RIGHT, -6, 6);
  lv_obj_remove_flag(mapa, LV_OBJ_FLAG_SCROLLABLE);
  robot = lv_obj_create(mapa);
  lv_obj_set_size(robot, 10, 10);
  lv_obj_set_style_radius(robot, LV_RADIUS_CIRCLE, 0);
  lv_obj_set_style_bg_color(robot, lv_palette_main(LV_PALETTE_RED), 0);

  lv_obj_t* parar = lv_button_create(pant);
  lv_obj_set_style_bg_color(parar, lv_palette_main(LV_PALETTE_RED), 0);
  lv_label_set_text(lv_label_create(parar), "PARAR");
  lv_obj_align(parar, LV_ALIGN_BOTTOM_RIGHT, -6, -6);
  lv_obj_add_event_cb(parar, alParar, LV_EVENT_CLICKED, nullptr);

  sliderVmax = lv_slider_create(pant);
  lv_slider_set_range(sliderVmax, 10, 100);    // 0,1–1,0 m/s
  lv_slider_set_value(sliderVmax, 50, LV_ANIM_OFF);
  lv_obj_set_width(sliderVmax, 120);
  lv_obj_align(sliderVmax, LV_ALIGN_BOTTOM_LEFT, 14, -12);
  lv_obj_add_event_cb(sliderVmax, alVmax, LV_EVENT_VALUE_CHANGED,
                      nullptr);
  lblPose = lv_label_create(pant);
  lv_obj_align(lblPose, LV_ALIGN_BOTTOM_RIGHT, -6, -50);
}

void setup() {
  Serial.begin(115200);
  lvPuertoIniciar();
  crearInterfaz();
  enlaceIniciar();
}

void loop() {
  static uint32_t tOrden = 0;
  if (millis() - tOrden >= 100) {      // 10 órdenes por segundo
    tOrden = millis();
    enlaceEnviar(orden);
  }
  Pose p;
  if (enlaceRecibir(p)) {
    // 2 m de mapa en 130 px; el origen, en el centro
    const int px = 65 + p.x * 65 - 5, py = 65 - p.y * 65 - 5;
    lv_obj_set_pos(robot, constrain(px, 0, 120), constrain(py, 0, 120));
    lv_label_set_text_fmt(lblPose, "x %.2f  y %.2f\ntheta %.0f",
                          p.x, p.y, p.theta * 57.2958f);
  }
  const uint32_t espera = lv_timer_handler();
  delay(espera < 5 ? espera : 5);
}
