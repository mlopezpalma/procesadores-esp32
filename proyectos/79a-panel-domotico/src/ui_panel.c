/* Interfaz del panel (ver ui_panel.h): barra superior y tres
 * pestañas a la izquierda. Resumen con cuatro tarjetas, Luces con
 * una fila por aparato y Gráficas con la curva del día. */
#include "ui_panel.h"
#include <stdio.h>

LV_FONT_DECLARE(fuente_20) /* DejaVu Sans 20 px, con tildes */
LV_FONT_DECLARE(fuente_48) /* solo cifras, «,», «-», «°» y «C» */

static ui_orden_cb_t ordenar;
static lv_obj_t *tabview, *lbl_hora, *lbl_red;
static lv_obj_t *lbl_valor[N_SENSORES];
static lv_obj_t *sw[N_APARATOS], *sl[N_APARATOS], *lbl_nota[N_APARATOS];
static lv_obj_t *grafica;
static lv_chart_series_t *serie[N_SENSORES];

/* «21.5» → «21,5»: coma decimal, como en el resto del libro */
static void con_coma(char *s) {
  for (; *s; s++)
    if (*s == '.') *s = ',';
}

/* ---------- Barra superior ---------- */
static void crear_barra(lv_obj_t *scr) {
  lv_obj_t *barra = lv_obj_create(scr);
  lv_obj_set_size(barra, 800, 48);
  lv_obj_set_style_radius(barra, 0, 0);
  lv_obj_set_style_border_width(barra, 0, 0);
  lv_obj_set_scrollable(barra, false);
  lv_obj_t *titulo = lv_label_create(barra);
  lv_label_set_text(titulo, "Casa");
  lv_obj_align(titulo, LV_ALIGN_LEFT_MID, 4, 0);
  lbl_hora = lv_label_create(barra);
  lv_label_set_text(lbl_hora, "--:--");
  lv_obj_align(lbl_hora, LV_ALIGN_CENTER, 0, 0);
  lbl_red = lv_label_create(barra);
  lv_label_set_text(lbl_red, "");
  lv_obj_align(lbl_red, LV_ALIGN_RIGHT_MID, -4, 0);
}

/* ---------- Resumen: rejilla de 2 × 2 tarjetas ---------- */
static void crear_resumen(lv_obj_t *tab) {
  static const int32_t col[] = {LV_GRID_FR(1), LV_GRID_FR(1),
                                LV_GRID_TEMPLATE_LAST};
  static const int32_t fil[] = {LV_GRID_FR(1), LV_GRID_FR(1),
                                LV_GRID_TEMPLATE_LAST};
  lv_obj_set_grid_dsc_array(tab, col, fil);
  for (int j = 0; j < N_SENSORES; j++) {
    lv_obj_t *t = lv_obj_create(tab);
    lv_obj_set_grid_cell(t, LV_GRID_ALIGN_STRETCH, j % 2, 1,
                         LV_GRID_ALIGN_STRETCH, j / 2, 1);
    lv_obj_set_scrollable(t, false);
    lv_obj_t *nombre = lv_label_create(t);
    lv_label_set_text(nombre, SENSORES[j].nombre);
    lv_obj_align(nombre, LV_ALIGN_TOP_LEFT, 0, 0);
    lbl_valor[j] = lv_label_create(t);
    lv_obj_set_style_text_font(lbl_valor[j], &fuente_48, 0);
    lv_label_set_text(lbl_valor[j], "--");
    lv_obj_align(lbl_valor[j], LV_ALIGN_CENTER, -16, 8);
    lv_obj_t *u = lv_label_create(t);
    lv_label_set_text(u, SENSORES[j].unidad);
    lv_obj_align_to(u, lbl_valor[j], LV_ALIGN_OUT_RIGHT_BOTTOM, 6, -6);
    lv_obj_set_user_data(lbl_valor[j], u);
  }
}

/* ---------- Luces: una fila por aparato ---------- */
static void al_interruptor(lv_event_t *e) {
  const int i = (int)(intptr_t)lv_event_get_user_data(e);
  lv_obj_t *s = (lv_obj_t *)lv_event_get_target(e);
  const int quiere = lv_obj_has_state(s, LV_STATE_CHECKED);
  /* deshace: solo cambia cuando el aparato lo confirma */
  lv_obj_set_state(s, LV_STATE_CHECKED, !quiere);
  const int brillo = sl[i] ? lv_slider_get_value(sl[i]) : -1;
  if (ordenar) ordenar(i, quiere, brillo);
}

static void al_soltar_brillo(lv_event_t *e) {
  const int i = (int)(intptr_t)lv_event_get_user_data(e);
  if (ordenar) ordenar(i, 1, lv_slider_get_value(sl[i]));
}

static void crear_luces(lv_obj_t *tab) {
  lv_obj_set_flex_flow(tab, LV_FLEX_FLOW_COLUMN);
  lv_obj_set_style_pad_all(tab, 8, 0);
  lv_obj_set_style_pad_row(tab, 6, 0);    /* 5 filas en 432 px */
  for (int i = 0; i < N_APARATOS; i++) {
    lv_obj_t *f = lv_obj_create(tab);
    lv_obj_set_size(f, LV_PCT(100), 74);
    lv_obj_set_scrollable(f, false);
    lv_obj_t *n = lv_label_create(f);
    lv_label_set_text(n, APARATOS[i].nombre);
    lv_obj_align(n, LV_ALIGN_LEFT_MID, 0, -10);
    lbl_nota[i] = lv_label_create(f);
    lv_label_set_text(lbl_nota[i], "");
    lv_obj_align(lbl_nota[i], LV_ALIGN_LEFT_MID, 0, 14);
    if (APARATOS[i].regulable) {
      sl[i] = lv_slider_create(f);
      lv_slider_set_range(sl[i], 1, 254);   /* brillo de Z2M */
      lv_obj_set_width(sl[i], 220);
      lv_obj_align(sl[i], LV_ALIGN_RIGHT_MID, -100, 0);
      lv_obj_add_event_cb(sl[i], al_soltar_brillo, LV_EVENT_RELEASED,
                          (void *)(intptr_t)i);
    }
    sw[i] = lv_switch_create(f);
    lv_obj_set_size(sw[i], 72, 40);           /* dedo, no ratón */
    lv_obj_align(sw[i], LV_ALIGN_RIGHT_MID, 0, 0);
    lv_obj_add_event_cb(sw[i], al_interruptor, LV_EVENT_VALUE_CHANGED,
                        (void *)(intptr_t)i);
  }
}

/* ---------- Gráficas: el día entero, un punto cada 5 min ---------- */
static void crear_graficas(lv_obj_t *tab) {
  lv_obj_set_scrollable(tab, false);
  lv_obj_t *esc_y = lv_scale_create(tab);
  lv_scale_set_mode(esc_y, LV_SCALE_MODE_VERTICAL_LEFT);
  lv_scale_set_range(esc_y, -10, 40);           /* °C */
  lv_scale_set_total_tick_count(esc_y, 11);
  lv_scale_set_major_tick_every(esc_y, 2);
  lv_obj_set_size(esc_y, 40, 300);
  lv_obj_align(esc_y, LV_ALIGN_TOP_LEFT, 0, 10);
  grafica = lv_chart_create(tab);
  lv_obj_set_size(grafica, 560, 300);
  lv_obj_align(grafica, LV_ALIGN_TOP_LEFT, 44, 10);
  lv_chart_set_type(grafica, LV_CHART_TYPE_LINE);
  lv_chart_set_point_count(grafica, HIST_PUNTOS);
  lv_chart_set_axis_range(grafica, LV_CHART_AXIS_PRIMARY_Y, -100,
                          400);                 /* décimas de °C */
  lv_chart_set_div_line_count(grafica, 6, 5);
  lv_obj_set_style_pad_all(grafica, 0, 0); /* ejes = escalas */
  /* sin puntos, solo la línea */
  lv_obj_set_style_size(grafica, 0, 0, LV_PART_INDICATOR);
  lv_obj_t *esc_x = lv_scale_create(tab);
  lv_scale_set_mode(esc_x, LV_SCALE_MODE_HORIZONTAL_BOTTOM);
  lv_scale_set_range(esc_x, 0, 24);             /* horas */
  lv_scale_set_total_tick_count(esc_x, 25);
  lv_scale_set_major_tick_every(esc_x, 6);
  lv_obj_set_size(esc_x, 560, 30);
  lv_obj_align_to(esc_x, grafica, LV_ALIGN_OUT_BOTTOM_MID, 0, 0);
  const lv_palette_t color[N_SENSORES] = {
      LV_PALETTE_ORANGE, LV_PALETTE_GREY, LV_PALETTE_LIGHT_BLUE,
      LV_PALETTE_GREY};
  for (int j = 0; j < N_SENSORES; j++) {
    if (!SENSORES[j].historial) continue;
    serie[j] = lv_chart_add_series(grafica, lv_palette_main(color[j]),
                                   LV_CHART_AXIS_PRIMARY_Y);
    lv_chart_set_all_values(grafica, serie[j], LV_CHART_POINT_NONE);
  }
  lv_obj_t *ley = lv_label_create(tab);
  lv_label_set_text(ley, "Salón (naranja)\nExterior (azul)");
  lv_obj_align(ley, LV_ALIGN_TOP_RIGHT, 0, 10);
}

void ui_panel_crear(ui_orden_cb_t al_ordenar) {
  ordenar = al_ordenar;
  lv_display_t *d = lv_display_get_default();
  lv_theme_t *tema = lv_theme_default_init(
      d, lv_palette_main(LV_PALETTE_TEAL),
      lv_palette_main(LV_PALETTE_ORANGE), true, &fuente_20);
  lv_display_set_theme(d, tema);
  lv_obj_t *scr = lv_screen_active();
  crear_barra(scr);
  tabview = lv_tabview_create(scr);
  lv_obj_set_size(tabview, 800, 432);
  lv_obj_align(tabview, LV_ALIGN_BOTTOM_MID, 0, 0);
  lv_tabview_set_tab_bar_position(tabview, LV_DIR_LEFT);
  lv_tabview_set_tab_bar_size(tabview, 140);
  crear_resumen(lv_tabview_add_tab(tabview, "Resumen"));
  crear_luces(lv_tabview_add_tab(tabview, "Luces"));
  crear_graficas(lv_tabview_add_tab(tabview, "Gráficas"));
}

void ui_panel_aparato(int i, const aparato_t *a) {
  lv_obj_set_state(sw[i], LV_STATE_CHECKED,
                   a->estado == EST_ENCENDIDO);
  if (sl[i] && a->brillo > 0)
    lv_slider_set_value(sl[i], a->brillo, LV_ANIM_OFF);
  const char *nota = "";
  if (!a->disponible) nota = "no disponible";
  else if (a->pendiente) nota = "esperando respuesta";
  else if (a->fallo) nota = "sin respuesta";
  else if (a->estado == EST_DESCONOCIDO) nota = "estado desconocido";
  lv_label_set_text(lbl_nota[i], nota);
  if (a->disponible) lv_obj_remove_state(sw[i], LV_STATE_DISABLED);
  else lv_obj_add_state(sw[i], LV_STATE_DISABLED);
}

void ui_panel_sensor(int j, const sensor_t *s) {
  char txt[16];
  snprintf(txt, sizeof txt, SENSORES[j].unidad[0] == '%' ||
                            SENSORES[j].unidad[0] == 'W' ? "%.0f"
                                                         : "%.1f",
           (double)s->valor);
  con_coma(txt);
  lv_label_set_text(lbl_valor[j], txt);
  lv_obj_t *u = (lv_obj_t *)lv_obj_get_user_data(lbl_valor[j]);
  lv_obj_align_to(u, lbl_valor[j], LV_ALIGN_OUT_RIGHT_BOTTOM, 6, -6);
  if (!serie[j] || s->paso < 0) return;
  /* En el mismo paso de 5 min solo cambia un punto; al empezar
   * otro (o la primera vez) se copia la curva entera. */
  static int16_t paso_dibujado[N_SENSORES] = {-1, -1, -1, -1};
  const unsigned desde = s->paso == paso_dibujado[j] ? s->paso : 0;
  const unsigned hasta = s->paso == paso_dibujado[j]
                             ? (unsigned)s->paso + 1 : HIST_PUNTOS;
  for (unsigned k = desde; k < hasta; k++) {
    const int16_t v = s->dia[k];
    lv_chart_set_value_by_id(grafica, serie[j], k,
                             v == HIST_VACIO ? LV_CHART_POINT_NONE : v);
  }
  paso_dibujado[j] = s->paso;
  lv_chart_refresh(grafica);
}

void ui_panel_barra(const char *hora, const char *red) {
  lv_label_set_text(lbl_hora, hora);
  lv_label_set_text(lbl_red, red);
}

void ui_panel_pestana(int n) {
  lv_tabview_set_active(tabview, n, LV_ANIM_OFF);
}
