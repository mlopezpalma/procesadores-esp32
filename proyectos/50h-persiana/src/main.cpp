// 50h — Persiana Matter (Window Covering, enrollable) con dos relés.
// En Matter el porcentaje de elevación es «cerrado»: 0 % = abierta
// del todo, 100 % = cerrada. Sin final de carrera, la posición se
// estima por tiempo: RECORRIDO_MS de abierta a cerrada. Un relé
// sube y otro baja; nunca los dos a la vez (enclavamiento software
// con una pausa de PAUSA_MS para invertir el motor).
#include <Arduino.h>
#include <Matter.h>
#include "matter_comun.h"

#if CONFIG_IDF_TARGET_ESP32S3 || CONFIG_IDF_TARGET_ESP32C3
constexpr uint8_t PIN_SUBIR = 4, PIN_BAJAR = 5;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr uint8_t PIN_SUBIR = 18, PIN_BAJAR = 19;
#else
constexpr uint8_t PIN_SUBIR = 10, PIN_BAJAR = 11;   // ESP32-H2
#endif
constexpr uint32_t RECORRIDO_MS = 20000;   // mídelo en tu persiana
constexpr uint32_t PAUSA_MS = 500;

MatterWindowCovering persiana;
volatile int objetivo = 0;   // % cerrado pedido (tarea de Matter)
float posicion = 0;          // % cerrado estimado
int sentido = 0;             // +1 baja, -1 sube, 0 parada
uint32_t tAnterior = 0, tParada = 0;

void motor(int s) {
  if (s != 0 && sentido != 0 && s != sentido) s = 0;  // invertir:
  digitalWrite(PIN_SUBIR, s < 0 ? HIGH : LOW);        // antes parar
  digitalWrite(PIN_BAJAR, s > 0 ? HIGH : LOW);
  if (s == 0 && sentido != 0) tParada = millis();
  sentido = s;
  persiana.setOperationalState(MatterWindowCovering::LIFT,
      s > 0 ? MatterWindowCovering::MOVING_DOWN_OR_CLOSE
    : s < 0 ? MatterWindowCovering::MOVING_UP_OR_OPEN
            : MatterWindowCovering::STALL);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_SUBIR, OUTPUT);
  pinMode(PIN_BAJAR, OUTPUT);
  elegirRed();
  persiana.begin(0, 0, MatterWindowCovering::ROLLERSHADE);
  persiana.onGoToLiftPercentage([](uint8_t pct) {
    objetivo = pct;
    return true;
  });
  persiana.onOpen([]() { objetivo = 0; return true; });
  persiana.onClose([]() { objetivo = 100; return true; });
  persiana.onStop([]() { objetivo = -1; return true; });  // parar
  identidad("Persiana 50h");
  Matter.begin();
  mostrarCodigos();
  matterWaitUntilReady();
  motor(0);
  tAnterior = millis();
}

void loop() {
  matterRestartIfNoFabric();
  uint32_t ahora = millis();
  posicion += sentido * 100.0f * (ahora - tAnterior) / RECORRIDO_MS;
  posicion = constrain(posicion, 0.0f, 100.0f);
  tAnterior = ahora;
  int meta = objetivo;
  if (meta < 0) {                         // orden de parada
    objetivo = meta = (int)lroundf(posicion);
  }
  int quiere = (meta > posicion + 0.5f) ? 1
             : (meta < posicion - 0.5f) ? -1 : 0;
  bool pausado = ahora - tParada > PAUSA_MS;
  if (quiere != sentido && (quiere == 0 || pausado)) {
    motor(quiere);
    if (quiere == 0) {                    // llegó: informa
      persiana.setCurrentLiftPercent100ths(lroundf(posicion * 100));
      Serial.printf("Persiana al %.0f %% cerrada\n", posicion);
    }
  }
  delay(20);
}
