/* Simulador en una ventana SDL: el ratón hace de dedo. */
#include <lvgl.h>
#include <unistd.h>
#include "sala.h"
#include "ui_termostato.h"

int main(void) {
  lv_init();
  lv_sdl_window_create(320, 240);    /* registra también el tick */
  lv_sdl_mouse_create();
  ui_termostato_crear();
  bool calentando = false;
  uint32_t t_previo = lv_tick_get();
  while (1) {
    if (lv_tick_elaps(t_previo) >= 1000) {
      t_previo += 1000;
      simular_sala(10.0f, calentando);
      ajustes_t a = ui_termostato_ajustes();
      calentando = termostato_decidir(t_sala, &a, calentando);
      ui_termostato_mostrar(t_sala, calentando);
    }
    uint32_t espera = lv_timer_handler();
    usleep(1000 * (espera < 5 ? espera : 5));
  }
}
