// Salida de la luz 74b. El ojo percibe el brillo de forma casi
// logarítmica: un PWM lineal haría que los primeros niveles subieran
// de golpe y los últimos no se notaran. Con gamma 2,2 los pasos se
// ven iguales. El estado se guarda en NVS, pero no en cada cambio:
// al arrastrar el regulador en Home Assistant llegan decenas de
// niveles por segundo y la flash tiene ciclos de borrado limitados.
#include "salida.h"

#include <Preferences.h>
#include <math.h>

#include "config.h"
#include "pines.h"

static Preferences nvs;
static bool estadoGuardado = false;
static uint8_t nivelGuardado = 0;
static bool estadoAhora = false;
static uint8_t nivelAhora = 254;
static uint32_t ultimoCambio = 0;

uint16_t salida::ciclo(uint8_t nivel) {
  if (nivel == 0) return 0;
  const float maximo = (1 << PWM_BITS) - 1;
  const float c = maximo * powf(nivel / 254.0f, GAMMA);
  return (uint16_t)max(1.0f, roundf(c));   // nivel 1: aún se ve
}

void salida::iniciar(bool& estado, uint8_t& nivel) {
  ledcAttach(PIN_PWM, PWM_HZ, PWM_BITS);
  nvs.begin("libro73b", false);
  estado = estadoGuardado = nvs.getBool("estado", false);
  nivel = nivelGuardado = nvs.getUChar("nivel", 254);
  aplicar(estado, nivel);
}

void salida::aplicar(bool estado, uint8_t nivel) {
  ledcWrite(PIN_PWM, estado ? ciclo(nivel) : 0);
  estadoAhora = estado;
  nivelAhora = nivel;
  ultimoCambio = millis();
}

void salida::atender() {
  const bool cambio = estadoAhora != estadoGuardado ||
                      nivelAhora != nivelGuardado;
  if (!cambio || millis() - ultimoCambio < GUARDAR_TRAS_MS) return;
  nvs.putBool("estado", estadoAhora);
  nvs.putUChar("nivel", nivelAhora);
  estadoGuardado = estadoAhora;
  nivelGuardado = nivelAhora;
}
