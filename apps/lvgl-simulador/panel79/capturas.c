/* Sin ventana: dibuja el panel de 79a en memoria con un día
 * simulado, deja cada aparato en un estado distinto y guarda las
 * tres pestañas en PPM. Imprime en JSON la memoria que usa LVGL.
 * Uso: capturas79 carpeta_de_salida */
#include <lvgl.h>
#include <math.h>
#include <stdio.h>
#include "ui_panel.h"

#define W 800
#define H 480
static uint16_t marco[W * H];                /* RGB565 */
static uint32_t ms = 0;                      /* tiempo virtual */
static panel_t casa;

static uint32_t tick(void) { return ms; }

static void volcar(lv_display_t *d, const lv_area_t *a, uint8_t *px) {
  const uint16_t *p = (const uint16_t *)px;
  for (int y = a->y1; y <= a->y2; y++)
    for (int x = a->x1; x <= a->x2; x++) marco[y * W + x] = *p++;
  lv_display_flush_ready(d);
}

static void avanzar(uint32_t t) {
  for (uint32_t k = 0; k < t; k += 5) { ms += 5; lv_timer_handler(); }
}

static void recibir(const char *tema, const char *carga, uint32_t s) {
  const uint32_t c = panel_mensaje(&casa, tema, carga, s);
  for (int i = 0; i < N_APARATOS; i++)
    if (c & CAMBIO_APARATO(i)) ui_panel_aparato(i, &casa.ap[i]);
  for (int j = 0; j < N_SENSORES; j++)
    if (c & CAMBIO_SENSOR(j)) ui_panel_sensor(j, &casa.se[j]);
}

/* La orden se prepara como en la placa, pero aquí nadie contesta */
static char ultimo_tema[96], ultima_carga[64];
static void al_ordenar(int i, int encender, int brillo) {
  if (panel_orden(&casa, i, encender, brillo, ms, ultimo_tema,
                  sizeof ultimo_tema, ultima_carga,
                  sizeof ultima_carga))
    ui_panel_aparato(i, &casa.ap[i]);
}

static int guardar(const char *dir, const char *nombre) {
  char ruta[512];
  snprintf(ruta, sizeof ruta, "%s/panel-%s.ppm", dir, nombre);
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
  static uint16_t buf[W * 40];                /* como en la placa */
  lv_init();
  lv_tick_set_cb(tick);
  lv_display_t *d = lv_display_create(W, H);
  lv_display_set_buffers(d, buf, NULL, sizeof buf,
                         LV_DISPLAY_RENDER_MODE_PARTIAL);
  lv_display_set_flush_cb(d, volcar);
  panel_iniciar(&casa);
  ui_panel_crear(al_ordenar);
  /* Un día hasta las 16:00, una medida por minuto (modelo de 79a) */
  char c[64];
  for (uint32_t s = 0; s < 16 * 3600; s += 60) {
    const float h = s / 3600.0f;
    snprintf(c, sizeof c, "{\"temperature\":%.1f,\"humidity\":52}",
             21 + 1.5f * sinf((h - 9) * 0.2618f));
    recibir("zigbee2mqtt/salon/sensor", c, s);
    snprintf(c, sizeof c, "%.1f", 12 + 6 * sinf((h - 9) * 0.2618f));
    recibir("casa/exterior/temperatura", c, s);
  }
  recibir("casa/energia/potencia", "742", 16 * 3600);
  /* Estados: confirmado, confirmado, sin respuesta, apagado, espera */
  recibir("zigbee2mqtt/salon/lampara",
          "{\"state\":\"ON\",\"brightness\":180}", 0);
  recibir("zigbee2mqtt/cocina/techo", "{\"state\":\"OFF\"}", 0);
  recibir("casa/nodo-reles/r1/estado", "OFF", 0);
  recibir("casa/nodo-reles/r2/estado", "OFF", 0);
  al_ordenar(2, 1, 60);                       /* la mesilla calla */
  avanzar(3500);
  const uint32_t cambios = panel_tick(&casa, ms);
  for (int i = 0; i < N_APARATOS; i++)
    if (cambios & CAMBIO_APARATO(i)) ui_panel_aparato(i, &casa.ap[i]);
  al_ordenar(4, 1, -1);                       /* recién pedido */
  ui_panel_barra("16:00", "MQTT conectado");
  const char *nombres[3] = {"resumen", "luces", "graficas"};
  for (int n = 0; n < 3; n++) {
    ui_panel_pestana(n);
    avanzar(200);
    if (guardar(dir, nombres[n])) return 1;
  }
  lv_mem_monitor_t mon;
  lv_mem_monitor(&mon);
  printf("{\"lv_mem_total\": %u, \"lv_mem_usada\": %u, "
         "\"lv_mem_max\": %u, \"punteros\": %u, "
         "\"orden\": \"%s %s\"}\n",
         (unsigned)mon.total_size,
         (unsigned)(mon.total_size - mon.free_size),
         (unsigned)mon.max_used, (unsigned)sizeof(void *), ultimo_tema,
         ultima_carga);
  return 0;
}
