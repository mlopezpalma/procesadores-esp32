// Malla WiFi con painlessMesh: cada nodo difunde cada 5 s su
// temperatura interna simulada y muestra lo que recibe y la
// topología. Todos los nodos llevan el mismo programa.
#include <Arduino.h>
#include <painlessMesh.h>

#if __has_include("secretos.h")
#include "secretos.h"              // MALLA_SSID y MALLA_CLAVE
#else
#include "secretos.ejemplo.h"
#endif
constexpr uint16_t MALLA_PUERTO = 5555;

Scheduler planificador;            // TaskScheduler: tareas cooperativas
painlessMesh malla;

void difundir();
Task tareaDifundir(5000, TASK_FOREVER, &difundir);

void difundir() {
  String msg = "nodo " + String(malla.getNodeId()) + " t=" +
               String(millis() / 1000) + " s";
  malla.sendBroadcast(msg);
}

void alRecibir(uint32_t origen, String& msg) {
  Serial.printf("de %lu: %s\n", origen, msg.c_str());
}

void alCambiar() {
  Serial.printf("topología: %s\n",
                malla.subConnectionJson().c_str());
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  malla.setDebugMsgTypes(ERROR | STARTUP);
  malla.init(MALLA_SSID, MALLA_CLAVE, &planificador, MALLA_PUERTO);
  malla.onReceive(&alRecibir);
  malla.onChangedConnections(&alCambiar);
  planificador.addTask(tareaDifundir);
  tareaDifundir.enable();
  Serial.printf("soy el nodo %lu\n", malla.getNodeId());
}

void loop() {
  malla.update();                  // también corre el planificador
}
