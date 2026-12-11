// Capítulo 37 — LVGL 9 en el CYD: el puerto mínimo (pantalla con
// dos búferes y DMA, táctil y tick), un botón, un deslizador y la
// medida del rendimiento hecha por el propio programa.
#include <Arduino.h>
#include "lv_puerto.h"

static lv_obj_t* etiqueta;
static uint32_t pulsaciones = 0;

static void alPulsar(lv_event_t*) {
  lv_label_set_text_fmt(etiqueta, "Pulsado %lu veces",
                        (unsigned long)++pulsaciones);
}

static void alMover(lv_event_t* e) {
  lv_obj_t* s = (lv_obj_t*)lv_event_get_target(e);
  lv_label_set_text_fmt(etiqueta, "Valor: %ld",
                        (long)lv_slider_get_value(s));
}

void setup() {
  Serial.begin(115200);
  lvPuertoIniciar();
  lv_obj_t* pantalla = lv_screen_active();

  lv_obj_t* boton = lv_button_create(pantalla);
  lv_obj_align(boton, LV_ALIGN_TOP_MID, 0, 20);
  lv_obj_add_event_cb(boton, alPulsar, LV_EVENT_CLICKED, nullptr);
  lv_label_set_text(lv_label_create(boton), "Pulsa");

  lv_obj_t* barra = lv_slider_create(pantalla);
  lv_obj_set_width(barra, 260);
  lv_obj_align(barra, LV_ALIGN_CENTER, 0, 0);
  lv_obj_add_event_cb(barra, alMover, LV_EVENT_VALUE_CHANGED,
                      nullptr);

  etiqueta = lv_label_create(pantalla);
  lv_obj_set_style_text_font(etiqueta, &lv_font_montserrat_20, 0);
  lv_label_set_text(etiqueta, "Hola, LVGL 9");
  lv_obj_align(etiqueta, LV_ALIGN_BOTTOM_MID, 0, -40);
}

void loop() {
  static uint32_t tSeg = millis();
  const uint32_t espera = lv_timer_handler();   // dibuja y atiende
  if (millis() - tSeg >= 1000) {
    tSeg += 1000;
    const LvEstadisticas e = lvPuertoLeerYBorrar();
    Serial.printf("volcados/s %lu  píxeles/s %lu  µs en flush %lu\n",
                  e.volcados, e.pixeles, e.usVolcado);
  }
  delay(espera < 5 ? espera : 5);   // cede la CPU sin pasarse
}
