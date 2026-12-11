// Osciloscopio con LVGL 9: lv_chart con los 300 valores de golpe,
// deslizador vertical para el disparo y botonera de base de tiempo.
#include "ui_osciloscopio.h"
#include <lvgl.h>

static QueueHandle_t cola;
static volatile int *nivel, *diezmado;
static lv_obj_t *grafica, *info;
static lv_chart_series_t* serie;
static int32_t valores[PUNTOS];
static const char* BASES[] = {"x1", "x2", "x5", "x10", ""};
static const int FACTOR[] = {1, 2, 5, 10};

static void alNivel(lv_event_t* e) {
  *nivel = lv_slider_get_value((lv_obj_t*)lv_event_get_target(e));
}

static void alBase(lv_event_t* e) {
  lv_obj_t* m = (lv_obj_t*)lv_event_get_target(e);
  *diezmado = FACTOR[lv_buttonmatrix_get_selected_button(m)];
}

static void alTemporizador(lv_timer_t*) {
  Traza t;
  if (xQueueReceive(cola, &t, 0) != pdTRUE) return;
  for (int i = 0; i < PUNTOS; i++) valores[i] = t.y[i];
  lv_chart_set_series_values(grafica, serie, valores, PUNTOS);
  // 30 puntos por división: 10 divisiones horizontales
  lv_label_set_text_fmt(info, "%.0f us/div  %.0f Hz  %s",
                        t.usPorPunto * 30, t.hz,
                        t.disparada ? "" : "(sin disparo)");
}

void uiOsciloscopioCrear(QueueHandle_t c, volatile int* n,
                         volatile int* d) {
  cola = c; nivel = n; diezmado = d;
  lv_obj_t* p = lv_screen_active();
  grafica = lv_chart_create(p);
  lv_obj_set_size(grafica, 280, 180);
  lv_obj_align(grafica, LV_ALIGN_TOP_LEFT, 0, 0);
  lv_chart_set_point_count(grafica, PUNTOS);
  lv_chart_set_axis_range(grafica, LV_CHART_AXIS_PRIMARY_Y, 0, 4095);
  lv_chart_set_div_line_count(grafica, 8, 10);
  lv_obj_set_style_size(grafica, 0, 0, LV_PART_INDICATOR);
  serie = lv_chart_add_series(grafica,
      lv_palette_main(LV_PALETTE_YELLOW), LV_CHART_AXIS_PRIMARY_Y);

  lv_obj_t* s = lv_slider_create(p);           // nivel de disparo
  lv_obj_set_size(s, 14, 160);
  lv_obj_align(s, LV_ALIGN_TOP_RIGHT, -12, 10);
  lv_slider_set_range(s, 0, 4095);
  lv_slider_set_value(s, *nivel, LV_ANIM_OFF);
  lv_obj_add_event_cb(s, alNivel, LV_EVENT_VALUE_CHANGED, nullptr);

  lv_obj_t* m = lv_buttonmatrix_create(p);     // base de tiempo
  lv_buttonmatrix_set_map(m, BASES);
  lv_buttonmatrix_set_one_checked(m, true);
  lv_buttonmatrix_set_button_ctrl_all(m,
                                      LV_BUTTONMATRIX_CTRL_CHECKABLE);
  lv_buttonmatrix_set_button_ctrl(m, 0, LV_BUTTONMATRIX_CTRL_CHECKED);
  lv_obj_set_size(m, 200, 40);
  lv_obj_align(m, LV_ALIGN_BOTTOM_LEFT, 0, 0);
  lv_obj_add_event_cb(m, alBase, LV_EVENT_VALUE_CHANGED, nullptr);

  info = lv_label_create(p);
  lv_obj_align(info, LV_ALIGN_BOTTOM_RIGHT, -2, -48);
  lv_timer_create(alTemporizador, 50, nullptr);  // hasta 20 trazas/s
}
