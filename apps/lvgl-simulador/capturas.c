/* Sin ventana: dibuja la interfaz en memoria, pulsa «Ajustes» con
 * un dedo virtual y guarda las dos pantallas en PPM (P6).
 * Uso: capturas carpeta_de_salida */
#include <lvgl.h>
#include <stdio.h>
#include "ui_termostato.h"

#define W 320
#define H 240
static uint16_t marco[W * H];                 /* RGB565 */
static uint32_t ms = 0;                       /* tiempo virtual */
static int dedo_x = -1, dedo_y = -1;          /* -1: sin dedo */

static uint32_t tick(void) { return ms; }

static void volcar(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
  const uint16_t *p = (const uint16_t *)px;
  for (int y = a->y1; y <= a->y2; y++)
    for (int x = a->x1; x <= a->x2; x++) marco[y * W + x] = *p++;
  lv_display_flush_ready(d);
}

static void leer(lv_indev_t *i, lv_indev_data_t *d) {
  (void)i;
  d->state = dedo_x < 0 ? LV_INDEV_STATE_RELEASED
                        : LV_INDEV_STATE_PRESSED;
  if (dedo_x >= 0) { d->point.x = dedo_x; d->point.y = dedo_y; }
}

static void avanzar(uint32_t t) {             /* t ms de reloj */
  for (uint32_t k = 0; k < t; k += 5) { ms += 5; lv_timer_handler(); }
}

static int guardar(const char *ruta) {
  FILE *f = fopen(ruta, "wb");
  if (!f) return 1;
  fprintf(f, "P6\n%d %d\n255\n", W, H);
  for (int i = 0; i < W * H; i++) {
    uint16_t c = marco[i];
    unsigned char rgb[3] = {(unsigned char)((c >> 11) * 255 / 31),
                            (unsigned char)(((c >> 5) & 63) * 255 / 63),
                            (unsigned char)((c & 31) * 255 / 31)};
    fwrite(rgb, 1, 3, f);
  }
  return fclose(f);
}

int main(int argc, char **argv) {
  const char *dir = argc > 1 ? argv[1] : ".";
  char ruta[512];
  static uint16_t buf[W * H / 10];
  lv_init();
  lv_tick_set_cb(tick);
  lv_display_t *d = lv_display_create(W, H);
  lv_display_set_buffers(d, buf, NULL, sizeof buf,
                         LV_DISPLAY_RENDER_MODE_PARTIAL);
  lv_display_set_flush_cb(d, volcar);
  lv_indev_t *t = lv_indev_create();
  lv_indev_set_type(t, LV_INDEV_TYPE_POINTER);
  lv_indev_set_read_cb(t, leer);
  ui_termostato_crear();
  ui_termostato_mostrar(19.6f, true);
  avanzar(500);
  snprintf(ruta, sizeof ruta, "%s/termostato-principal.ppm", dir);
  if (guardar(ruta)) return 1;
  dedo_x = 260; dedo_y = 215;                 /* botón «Ajustes» */
  avanzar(100);
  dedo_x = -1;
  avanzar(1000);                              /* animación de 300 ms */
  snprintf(ruta, sizeof ruta, "%s/termostato-ajustes.ppm", dir);
  if (guardar(ruta)) return 1;
  printf("capturas en %s\n", dir);
  return 0;
}
