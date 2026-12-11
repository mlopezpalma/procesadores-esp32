/* Interfaz del termostato con LVGL 9. C puro: la compila el ESP32
 * y también el simulador del PC (apps/lvgl-simulador). */
#pragma once
#include <stdbool.h>
#include <lvgl.h>

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
  float consigna;      /* °C pedidos */
  float histeresis;    /* °C de banda muerta */
  bool eco;            /* resta 2 °C a la consigna */
} ajustes_t;

void ui_termostato_crear(void);
void ui_termostato_mostrar(float temperatura, bool calentando);
ajustes_t ui_termostato_ajustes(void);
/* Control todo o nada con histéresis: decide si calentar. */
bool termostato_decidir(float t, const ajustes_t* a, bool antes);

#ifdef __cplusplus
}
#endif
