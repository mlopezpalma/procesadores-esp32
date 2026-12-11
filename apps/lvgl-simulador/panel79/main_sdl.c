/* El panel de 79a en una ventana SDL2 de 800 × 480: el ratón hace de
 * dedo. Las órdenes las contesta una casa mínima en el propio PC. */
#include <lvgl.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "ui_panel.h"

static panel_t casa;

static void aplicar(uint32_t c) {
  for (int i = 0; i < N_APARATOS; i++)
    if (c & CAMBIO_APARATO(i)) ui_panel_aparato(i, &casa.ap[i]);
  for (int j = 0; j < N_SENSORES; j++)
    if (c & CAMBIO_SENSOR(j)) ui_panel_sensor(j, &casa.se[j]);
}

/* La orden vuelve como confirmación: «…/set» → estado */
static void al_ordenar(int i, int encender, int brillo) {
  char tema[96], carga[64], t2[96];
  if (!panel_orden(&casa, i, encender, brillo, lv_tick_get(), tema,
                   sizeof tema, carga, sizeof carga)) return;
  printf("%s %s\n", tema, carga);
  snprintf(t2, sizeof t2, "%.*s%s", (int)(strstr(tema, "/set") - tema),
           tema, carga[0] == '{' ? "" : "/estado");
  aplicar(panel_mensaje(&casa, t2, carga, SIN_HORA));
}

int main(void) {
  lv_init();
  lv_display_t *d = lv_sdl_window_create(800, 480);
  (void)d;
  lv_sdl_mouse_create();
  panel_iniciar(&casa);
  ui_panel_crear(al_ordenar);
  for (uint32_t k = 0;; k++) {
    if (k % 200 == 0) {                         /* cada segundo */
      char c[48];
      const float h = fmodf(k / 200.0f, 24);    /* 1 s = 1 h */
      snprintf(c, sizeof c, "%.1f", 12 + 6 * sinf((h - 9) * 0.2618f));
      aplicar(panel_mensaje(&casa, "casa/exterior/temperatura", c,
                            (uint32_t)(h * 3600)));
    }
    aplicar(panel_tick(&casa, lv_tick_get()));
    lv_timer_handler();
    lv_delay_ms(5);
  }
}
