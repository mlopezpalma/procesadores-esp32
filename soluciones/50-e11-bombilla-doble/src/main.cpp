// Ejercicio 50.11 — 50a con doble pulsación de BOOT: enciende la luz
// y escribe el estado del nodo (puesta en marcha, sesión y red).
// Base: 50a — Bombilla Matter on/off con un LED (cluster On/Off).
// Endpoint 1: tipo de dispositivo On/Off Light. La app (Google,
// Apple, Alexa, Home Assistant o chip-tool) la enciende y apaga; el
// pulsador BOOT también, y una pulsación larga (más de 5 s) borra
// los fabrics (Matter.decommission()) para volver a emparejarla.
// Cambia el discriminador y el código de acceso de prueba para que
// los compruebes con python -m matter codigos.
#include <Arduino.h>
#include <Matter.h>
#include <Preferences.h>
#include "matter_comun.h"

#if CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_LED = 4;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_LED = 18;
#else
constexpr uint8_t PIN_LED = 10;     // ESP32-H2
#endif
constexpr uint16_t DISCRIMINADOR = 0x494;   // 12 bits: 1172
constexpr uint32_t CODIGO = 20251949;       // 27 bits, no trivial

MatterOnOffLight bombilla;
MatterButton boton;
Preferences prefs;          // recuerda el estado tras un corte

// Llamada desde la tarea de Matter cuando un controlador escribe
// OnOff. Devolver false rechazaría el cambio.
bool alCambiar(bool encendida) {
  digitalWrite(PIN_LED, encendida ? HIGH : LOW);
  prefs.putBool("on", encendida);
  Serial.printf("OnOff = %s\n", encendida ? "1" : "0");
  return true;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  boton.begin(BOOT_PIN);
  boton.setDoubleClickGapMs(400);  // sin esto no hay doble clic
  prefs.begin("bombilla", false);

  elegirRed();
  bombilla.begin(prefs.getBool("on", false));  // crea el endpoint 1
  bombilla.onChange(alCambiar);
  identidad("Bombilla 50a");
  Matter.setSetupDiscriminator(DISCRIMINADOR);
  Matter.setSetupPasscode(CODIGO);
  Matter.begin();                 // arranca la pila Matter
  mostrarCodigos();
  matterWaitUntilReady();         // espera la puesta en marcha
  bombilla.updateAccessory();     // aplica el estado guardado al LED
}

void loop() {
  matterRestartIfNoFabric();      // si el controlador nos borra
  matterButtonEvent_t ev;
  while ((ev = boton.poll()) != MATTER_BUTTON_NONE) {
    if (ev == MATTER_BUTTON_CLICK) {
      bombilla.toggle();          // también se informa al controlador
    } else if (ev == MATTER_BUTTON_DOUBLE_CLICK) {
      bombilla.setOnOff(true);
      Serial.printf("Puesto en marcha: %s  sesión: %s  red: %s\n",
                    Matter.isDeviceCommissioned() ? "sí" : "no",
                    Matter.isOnline() ? "sí" : "no",
                    nombreRed(Matter.getActiveNetwork()));
    } else if (ev == MATTER_BUTTON_LONG_HOLD) {
      Serial.println("Borrando los fabrics...");
      Matter.decommission();
    }
  }
}
