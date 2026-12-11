/* Interfaz del panel domótico con LVGL 9.6 para 800 × 480. C puro:
 * la compilan el ESP32 y el simulador del PC (apps/lvgl-simulador/
 * panel79). Solo dibuja: las órdenes salen por una función que
 * registra el programa y los estados entran con ui_panel_*(). */
#pragma once
#include <lvgl.h>
#include "panel_logica.h"

#ifdef __cplusplus
extern "C" {
#endif

/* El dedo pide encender/apagar (brillo < 0: sin brillo). */
typedef void (*ui_orden_cb_t)(int aparato, int encender, int brillo);

void ui_panel_crear(ui_orden_cb_t al_ordenar);
void ui_panel_aparato(int i, const aparato_t *a);
void ui_panel_sensor(int j, const sensor_t *s);
void ui_panel_barra(const char *hora, const char *red);
void ui_panel_pestana(int n); /* 0 resumen, 1 luces, 2 gráficas */

#ifdef __cplusplus
}
#endif
