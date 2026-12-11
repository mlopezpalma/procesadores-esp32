// Tarea del comportamiento (núcleo 0, 50 Hz): copia de una vez lo que
// saben los sensores y el mando, ejecuta la máquina de estados de
// comportamiento.h y deja la orden (v, w) para la tarea de control.
#include "compartido.h"

void tareaComportamiento(void*) {
  robot::Comportamiento maquina;
  TickType_t ultimo = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&ultimo, pdMS_TO_TICKS(20));
    const int64_t t0 = esp_timer_get_time();
    robot::Entradas e;
    conCerrojo([&] {
      e.orden = comp.orden;
      comp.orden = robot::NINGUNA;          // la orden se consume
      e.vMando = comp.vMando;
      e.wMando = comp.wMando;
      e.tMando = comp.tMando;
      e.lineaVista = comp.lineaVista;
      e.eLinea = comp.eLinea;
      e.tLinea = comp.tLinea;
      e.dObst = comp.dObst;
      e.tObst = comp.tObst;
      e.dPersona = comp.dPersona;
      e.tPersona = comp.tPersona;
      e.inclinacion = comp.inclinacion;
      e.vBateria = comp.vBateria;
    });
    e.t = millis();
    if (isnan(e.vBateria)) e.vBateria = 12;  // sin INA219: no se vigila
    const robot::Salida s = maquina.paso(e);
    const uint32_t us = esp_timer_get_time() - t0;
    conCerrojo([&] {
      comp.vRef = s.v;
      comp.wRef = s.w;
      comp.estado = s.estado;
      comp.motivo = s.motivo;
      comp.latido++;
      maximo(comp.usComp, us);
    });
  }
}
