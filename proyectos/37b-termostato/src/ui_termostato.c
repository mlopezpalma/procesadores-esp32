/* Termostato: pantalla principal (arco de consigna, temperatura y
 * llama) y pantalla de ajustes, con transición animada. */
#include "ui_termostato.h"
#include <stdio.h>

LV_FONT_DECLARE(fuente_20)     /* DejaVu Sans 20 px con tildes */
LV_FONT_DECLARE(fuente_48)     /* solo cifras, «,», «°» y «C» */
LV_IMAGE_DECLARE(icono_llama); /* 32 × 32 RGB565A8 */

static lv_obj_t *pant_principal, *pant_ajustes;
static lv_obj_t *arco, *lbl_temp, *lbl_consigna, *llama;
static lv_obj_t *sw_eco, *sl_hist, *lbl_hist;
static lv_style_t estilo_tarjeta;
static ajustes_t ajustes = {21.0f, 0.5f, false};

/* Decimales con coma, como se escribe en España */
static void con_coma(char *s, size_t n, const char *fmt, float v) {
  snprintf(s, n, fmt, (double)v);
  for (char *p = s; *p; p++) if (*p == '.') *p = ',';
}

static void al_mover_arco(lv_event_t *e) {
  lv_obj_t *a = lv_event_get_target(e);
  ajustes.consigna = lv_arc_get_value(a) / 2.0f;  /* pasos de 0,5 */
  char s[32];
  con_coma(s, sizeof s, "Consigna %.1f °C", ajustes.consigna);
  lv_label_set_text(lbl_consigna, s);
}

static void al_cambiar_hist(lv_event_t *e) {
  lv_obj_t *s = lv_event_get_target(e);
  ajustes.histeresis = lv_slider_get_value(s) / 10.0f;
  char t[40];
  con_coma(t, sizeof t, "Histéresis %.1f °C", ajustes.histeresis);
  lv_label_set_text(lbl_hist, t);
}

static void al_cambiar_eco(lv_event_t *e) {
  ajustes.eco = lv_obj_has_state(lv_event_get_target(e),
                                 LV_STATE_CHECKED);
}

static void ir_a(lv_event_t *e) {
  lv_obj_t *destino = lv_event_get_user_data(e);
  lv_screen_load_anim(destino, destino == pant_ajustes
                      ? LV_SCREEN_LOAD_ANIM_MOVE_LEFT
                      : LV_SCREEN_LOAD_ANIM_MOVE_RIGHT,
                      300, 0, false);
}

static lv_obj_t *boton(lv_obj_t *padre, const char *texto,
                       lv_obj_t *destino) {
  lv_obj_t *b = lv_button_create(padre);
  lv_label_set_text(lv_label_create(b), texto);
  lv_obj_add_event_cb(b, ir_a, LV_EVENT_CLICKED, destino);
  return b;
}

static void crear_principal(void) {
  arco = lv_arc_create(pant_principal);
  lv_obj_set_size(arco, 200, 200);
  lv_obj_align(arco, LV_ALIGN_LEFT_MID, 5, 10);
  lv_arc_set_range(arco, 30, 60);             /* 15–30 °C × 2 */
  lv_arc_set_value(arco, (int)(ajustes.consigna * 2));
  lv_obj_add_event_cb(arco, al_mover_arco, LV_EVENT_VALUE_CHANGED,
                      NULL);

  lbl_temp = lv_label_create(pant_principal);
  lv_obj_set_style_text_font(lbl_temp, &fuente_48, 0);
  lv_obj_align_to(lbl_temp, arco, LV_ALIGN_CENTER, 0, -10);

  lbl_consigna = lv_label_create(pant_principal);
  lv_obj_set_style_text_font(lbl_consigna, &fuente_20, 0);
  lv_obj_align(lbl_consigna, LV_ALIGN_TOP_LEFT, 8, 6);
  lv_obj_send_event(arco, LV_EVENT_VALUE_CHANGED, NULL);

  llama = lv_image_create(pant_principal);
  lv_image_set_src(llama, &icono_llama);
  lv_obj_align(llama, LV_ALIGN_TOP_RIGHT, -40, 60);
  lv_obj_set_hidden(llama, true);

  lv_obj_t *b = boton(pant_principal, "Ajustes", pant_ajustes);
  lv_obj_align(b, LV_ALIGN_BOTTOM_RIGHT, -10, -10);
  lv_obj_set_style_text_font(lv_obj_get_child(b, 0), &fuente_20, 0);
}

/* Ajustes: una tarjeta con disposición flex en columna */
static void crear_ajustes(void) {
  lv_obj_t *tarjeta = lv_obj_create(pant_ajustes);
  lv_obj_add_style(tarjeta, &estilo_tarjeta, 0);
  lv_obj_set_size(tarjeta, 300, 170);
  lv_obj_align(tarjeta, LV_ALIGN_TOP_MID, 0, 8);
  lv_obj_set_flex_flow(tarjeta, LV_FLEX_FLOW_COLUMN);
  lv_obj_set_style_text_font(tarjeta, &fuente_20, 0);

  lv_obj_t *fila = lv_obj_create(tarjeta);   /* «Modo eco» + switch */
  lv_obj_remove_style_all(fila);
  lv_obj_set_size(fila, LV_PCT(100), LV_SIZE_CONTENT);
  lv_obj_set_flex_flow(fila, LV_FLEX_FLOW_ROW);
  lv_obj_set_flex_align(fila, LV_FLEX_ALIGN_SPACE_BETWEEN,
                        LV_FLEX_ALIGN_CENTER, LV_FLEX_ALIGN_CENTER);
  lv_label_set_text(lv_label_create(fila), "Modo económico");
  sw_eco = lv_switch_create(fila);
  lv_obj_add_event_cb(sw_eco, al_cambiar_eco, LV_EVENT_VALUE_CHANGED,
                      NULL);

  lbl_hist = lv_label_create(tarjeta);
  sl_hist = lv_slider_create(tarjeta);
  lv_obj_set_width(sl_hist, LV_PCT(95));
  lv_slider_set_range(sl_hist, 2, 20);       /* 0,2–2,0 °C × 10 */
  lv_slider_set_value(sl_hist, 5, LV_ANIM_OFF);
  lv_obj_add_event_cb(sl_hist, al_cambiar_hist,
                      LV_EVENT_VALUE_CHANGED, NULL);
  lv_obj_send_event(sl_hist, LV_EVENT_VALUE_CHANGED, NULL);

  lv_obj_t *b = boton(pant_ajustes, "Volver", pant_principal);
  lv_obj_align(b, LV_ALIGN_BOTTOM_LEFT, 10, -10);
}

void ui_termostato_crear(void) {
  lv_display_t *d = lv_display_get_default();
  lv_theme_t *tema = lv_theme_default_init(d,
      lv_palette_main(LV_PALETTE_ORANGE),
      lv_palette_main(LV_PALETTE_BLUE), true, &fuente_20);
  lv_display_set_theme(d, tema);              /* tema oscuro */
  lv_style_init(&estilo_tarjeta);
  lv_style_set_radius(&estilo_tarjeta, 12);
  lv_style_set_bg_color(&estilo_tarjeta, lv_color_hex(0x303030));
  lv_style_set_pad_row(&estilo_tarjeta, 10);
  pant_principal = lv_obj_create(NULL);  /* las dos pantallas */
  pant_ajustes = lv_obj_create(NULL);    /* antes que los botones */
  crear_principal();
  crear_ajustes();
  lv_screen_load(pant_principal);
  ui_termostato_mostrar(20.0f, false);
}

void ui_termostato_mostrar(float t, bool calentando) {
  char s[16];
  con_coma(s, sizeof s, "%.1f°C", t);
  lv_label_set_text(lbl_temp, s);
  lv_obj_set_hidden(llama, !calentando);
}

ajustes_t ui_termostato_ajustes(void) { return ajustes; }

bool termostato_decidir(float t, const ajustes_t *a, bool antes) {
  const float c = a->consigna - (a->eco ? 2.0f : 0.0f);
  if (t < c - a->histeresis / 2) return true;   /* frío: enciende */
  if (t > c + a->histeresis / 2) return false;  /* caliente: apaga */
  return antes;                                 /* banda: no cambia */
}
