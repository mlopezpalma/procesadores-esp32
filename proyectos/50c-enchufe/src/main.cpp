// 50c — Enchufe Matter (On/Off Plug-in Unit) con un módulo de relé.
// El relé conmuta la carga; el ESP32 solo mueve la entrada IN del
// módulo (que lleva su transistor y su diodo). El pulsador BOOT
// conmuta en local y, mantenido 5 s, borra los fabrics.
// AVISO: la tensión de red (230 V) mata. Prueba con una lámpara de
// 12 V o con el LED del propio módulo.
#include <Arduino.h>
#include <Matter.h>
#include "matter_comun.h"

#if CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_RELE = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_RELE = 19;
#else
constexpr uint8_t PIN_RELE = 11;    // ESP32-H2
#endif
constexpr bool RELE_ACTIVO_ALTO = true;   // cámbialo si tu módulo
                                          // se activa con LOW
MatterOnOffPlugin enchufe;
MatterButton boton;

void moverRele(bool on) {
  digitalWrite(PIN_RELE, on == RELE_ACTIVO_ALTO ? HIGH : LOW);
}

bool alCambiar(bool on) {
  moverRele(on);
  Serial.printf("Enchufe %s\n", on ? "conectado" : "desconectado");
  return true;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  moverRele(false);                 // arranca siempre desconectado
  boton.begin(BOOT_PIN);
  elegirRed();
  enchufe.begin(false);
  enchufe.onChange(alCambiar);
  identidad("Enchufe 50c");
  Matter.begin();
  mostrarCodigos();
  matterWaitUntilReady();
}

void loop() {
  matterRestartIfNoFabric();
  matterButtonEvent_t ev;
  while ((ev = boton.poll()) != MATTER_BUTTON_NONE) {
    if (ev == MATTER_BUTTON_CLICK) enchufe.toggle();
    if (ev == MATTER_BUTTON_LONG_HOLD) Matter.decommission();
  }
}
