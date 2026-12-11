// Capítulo 37 — Panel MQTT táctil: interruptores que publican
// órdenes, su estado real recibido del broker y la temperatura del
// salón en una gráfica. Sin red, funciona con una casa simulada.
#include <Arduino.h>
#include "lv_puerto.h"
#include "red.h"

static QueueHandle_t cola;
static lv_obj_t *sw[N_INTERRUPTORES], *lblTemp, *lblRed, *grafica;
static lv_chart_series_t* serie;

// El dedo pide; el estado del interruptor lo fija la respuesta del
// aparato (…/estado). Si no contesta, el interruptor no miente.
static void alPulsar(lv_event_t* e) {
  const int i = (int)(intptr_t)lv_event_get_user_data(e);
  lv_obj_t* s = (lv_obj_t*)lv_event_get_target(e);
  const bool quiere = lv_obj_has_state(s, LV_STATE_CHECKED);
  lv_obj_set_state(s, LV_STATE_CHECKED, !quiere);   // deshace
  redOrdenar(i, quiere);
}

static void alTemporizador(lv_timer_t*) {
  Mensaje m;
  while (xQueueReceive(cola, &m, 0) == pdTRUE) {
    if (m.interruptor >= 0) {
      lv_obj_set_state(sw[m.interruptor], LV_STATE_CHECKED,
                       m.encendido);
    } else {
      lv_label_set_text_fmt(lblTemp, "Salon %.1f C", m.valor);
      lv_chart_set_next_value(grafica, serie, lroundf(m.valor * 10));
    }
  }
  lv_label_set_text(lblRed, redEstado());
}

static void crearInterfaz() {
  lv_obj_t* lista = lv_list_create(lv_screen_active());
  lv_obj_set_size(lista, 160, 240);
  for (int i = 0; i < N_INTERRUPTORES; i++) {
    lv_obj_t* fila = lv_list_add_button(lista, nullptr, NOMBRE_INT[i]);
    sw[i] = lv_switch_create(fila);
    lv_obj_add_event_cb(sw[i], alPulsar, LV_EVENT_VALUE_CHANGED,
                        (void*)(intptr_t)i);
  }
  lblTemp = lv_label_create(lv_screen_active());
  lv_obj_align(lblTemp, LV_ALIGN_TOP_RIGHT, -8, 8);
  grafica = lv_chart_create(lv_screen_active());
  lv_obj_set_size(grafica, 150, 140);
  lv_obj_align(grafica, LV_ALIGN_RIGHT_MID, -4, 6);
  lv_chart_set_point_count(grafica, 60);           // un minuto
  lv_chart_set_axis_range(grafica, LV_CHART_AXIS_PRIMARY_Y, 150, 300);
  lv_chart_set_update_mode(grafica, LV_CHART_UPDATE_MODE_SHIFT);
  serie = lv_chart_add_series(grafica,
      lv_palette_main(LV_PALETTE_ORANGE), LV_CHART_AXIS_PRIMARY_Y);
  lblRed = lv_label_create(lv_screen_active());
  lv_obj_align(lblRed, LV_ALIGN_BOTTOM_RIGHT, -8, -8);
}

void setup() {
  Serial.begin(115200);
  cola = xQueueCreate(16, sizeof(Mensaje));
  lvPuertoIniciar();
  crearInterfaz();
  lv_timer_create(alTemporizador, 100, nullptr);
  redIniciar(cola);
}

void loop() {
  const uint32_t espera = lv_timer_handler();
  delay(espera < 5 ? espera : 5);
}
