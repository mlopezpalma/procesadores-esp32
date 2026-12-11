// Panel de sensores con LVGL 9: un lv_timer vacía la cola de
// muestras cada 100 ms y actualiza los widgets.
#include "ui_panel.h"
#include <lvgl.h>

static QueueHandle_t colaMuestras;
static lv_obj_t *grafica, *escala, *aguja, *tabla, *celda[4];
static lv_chart_series_t *serieT, *serieH;
static float minimo[3] = {1e9, 1e9, 1e9};
static float maximo[3] = {-1e9, -1e9, -1e9};
static const char* NOMBRE[3] = {"Temp. (C)", "Humedad (%)", "Presion"};

static void crearGrafica(lv_obj_t* pestana) {
  grafica = lv_chart_create(pestana);
  lv_obj_set_size(grafica, LV_PCT(100), LV_PCT(100));
  lv_chart_set_type(grafica, LV_CHART_TYPE_LINE);
  lv_chart_set_point_count(grafica, 150);          // 15 s
  lv_chart_set_update_mode(grafica, LV_CHART_UPDATE_MODE_SHIFT);
  lv_chart_set_axis_range(grafica, LV_CHART_AXIS_PRIMARY_Y, 0, 80);
  lv_chart_set_div_line_count(grafica, 4, 5);
  // sin círculos en los puntos: solo la línea
  lv_obj_set_style_size(grafica, 0, 0, LV_PART_INDICATOR);
  serieT = lv_chart_add_series(grafica,
      lv_palette_main(LV_PALETTE_RED), LV_CHART_AXIS_PRIMARY_Y);
  serieH = lv_chart_add_series(grafica,
      lv_palette_main(LV_PALETTE_BLUE), LV_CHART_AXIS_PRIMARY_Y);
}

static void crearMedidor(lv_obj_t* pestana) {
  escala = lv_scale_create(pestana);
  lv_obj_set_size(escala, 150, 150);
  lv_obj_center(escala);
  lv_scale_set_mode(escala, LV_SCALE_MODE_ROUND_INNER);
  lv_scale_set_range(escala, 10, 40);              // °C
  lv_scale_set_total_tick_count(escala, 31);
  lv_scale_set_major_tick_every(escala, 5);
  lv_scale_set_angle_range(escala, 270);
  lv_scale_set_rotation(escala, 135);
  aguja = lv_line_create(escala);
  lv_obj_set_style_line_width(aguja, 4, 0);
  lv_obj_set_style_line_rounded(aguja, true, 0);
}

// Rejilla de 2 × 2: columnas y filas de igual tamaño (LV_GRID_FR)
static void crearResumen(lv_obj_t* pestana) {
  static const int32_t col[] = {LV_GRID_FR(1), LV_GRID_FR(1),
                                LV_GRID_TEMPLATE_LAST};
  static const int32_t fil[] = {LV_GRID_FR(1), LV_GRID_FR(1),
                                LV_GRID_TEMPLATE_LAST};
  lv_obj_set_grid_dsc_array(pestana, col, fil);
  for (int i = 0; i < 4; i++) {
    celda[i] = lv_label_create(pestana);
    lv_obj_set_style_text_font(celda[i], &lv_font_montserrat_20, 0);
    lv_obj_set_grid_cell(celda[i], LV_GRID_ALIGN_CENTER, i % 2, 1,
                         LV_GRID_ALIGN_CENTER, i / 2, 1);
  }
}

static void crearTabla(lv_obj_t* pestana) {
  tabla = lv_table_create(pestana);
  lv_table_set_column_count(tabla, 3);
  lv_table_set_row_count(tabla, 4);
  lv_table_set_column_width(tabla, 0, 130);
  lv_table_set_column_width(tabla, 1, 70);
  lv_table_set_column_width(tabla, 2, 70);
  lv_table_set_cell_value(tabla, 0, 1, "min");
  lv_table_set_cell_value(tabla, 0, 2, "max");
  for (int i = 0; i < 3; i++) {
    lv_table_set_cell_value(tabla, i + 1, 0, NOMBRE[i]);
  }
}

// Cada 100 ms: vacía la cola. Si llegan varias muestras, todas
// van a la gráfica; los textos solo con la última.
static void alTemporizador(lv_timer_t*) {
  Muestra m;
  bool hay = false;
  while (xQueueReceive(colaMuestras, &m, 0) == pdTRUE) {
    hay = true;
    lv_chart_set_next_value(grafica, serieT, lroundf(m.v[0]));
    lv_chart_set_next_value(grafica, serieH, lroundf(m.v[1]));
    for (int i = 0; i < 3; i++) {
      minimo[i] = min(minimo[i], m.v[i]);
      maximo[i] = max(maximo[i], m.v[i]);
    }
  }
  if (!hay) return;
  lv_scale_set_line_needle_value(escala, aguja, 60, lroundf(m.v[0]));
  lv_label_set_text_fmt(celda[0], "%.1f C", m.v[0]);
  lv_label_set_text_fmt(celda[1], "%.0f %%", m.v[1]);
  lv_label_set_text_fmt(celda[2], "%.0f hPa", m.v[2]);
  for (int i = 0; i < 3; i++) {
    lv_table_set_cell_value_fmt(tabla, i + 1, 1, "%.1f", minimo[i]);
    lv_table_set_cell_value_fmt(tabla, i + 1, 2, "%.1f", maximo[i]);
  }
}

void uiPanelCrear(QueueHandle_t cola) {
  colaMuestras = cola;
  lv_obj_t* pestanas = lv_tabview_create(lv_screen_active());
  crearGrafica(lv_tabview_add_tab(pestanas, "Grafica"));
  crearMedidor(lv_tabview_add_tab(pestanas, "Medidor"));
  crearResumen(lv_tabview_add_tab(pestanas, "Resumen"));
  crearTabla(lv_tabview_add_tab(pestanas, "Tabla"));
  lv_timer_create(alTemporizador, 100, nullptr);
}

void uiPanelRendimiento(float cpuLvgl, uint32_t volcados) {
  lv_label_set_text_fmt(celda[3], "LVGL %.0f %%\n%lu volc/s", cpuLvgl,
                        (unsigned long)volcados);
}
